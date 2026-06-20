import streamlit as st
import time
import random

st.set_page_config(page_title="IPL Draft & Knockouts", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0b0d10; color: #cfd8dc; }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; background-color: #12161a; padding: 4px; border-radius: 6px; }
    .stTabs [data-baseweb="tab"] { background-color: #181d24; color: #78909c; border-radius: 4px; padding: 6px 14px; font-size: 13px; }
    .stTabs [aria-selected="true"] { background-color: #1e88e5 !important; color: #ffffff !important; font-weight: 600; }
    .chat-scroll { background-color: #07080a; border: 1px solid #263238; padding: 8px; height: 350px; overflow-y: auto; border-radius: 6px; margin-bottom: 5px; }
    .chat-msg-line { font-size: 11px; line-height: 1.3; margin-bottom: 2px; font-family: sans-serif; }
    .chat-user { color: #90caf9; font-weight: 600; }
    .chat-sys-alert { color: #ffb74d; font-weight: 500; font-style: italic; }
    .matchup-container { background: #14191f; border: 1px solid #2563eb; padding: 15px; border-radius: 6px; margin-bottom: 15px; }
    .voter-tag { background-color: #1e293b; padding: 2px 6px; border-radius: 3px; font-size: 10px; color: #38bdf8; margin-right: 4px; display: inline-block; }
</style>
""", unsafe_allow_html=True)

if "player_db" not in st.session_state:
    st.session_state.player_db = {
        "Virat Kohli": "Indian", "MS Dhoni": "Indian", "Rohit Sharma": "Indian",
        "Jasprit Bumrah": "Indian", "Suryakumar Yadav": "Indian", "Hardik Pandya": "Indian",
        "Yashasvi Jaiswal": "Indian", "Rinku Singh": "Indian", "Ruturaj Gaikwad": "Indian",
        "Rishabh Pant": "Indian", "Shreyas Iyer": "Indian", "Sanju Samson": "Indian",
        "David Miller": "Overseas", "Rashid Khan": "Overseas", "Jos Buttler": "Overseas",
        "Heinrich Klaasen": "Overseas", "Travis Head": "Overseas", "Glenn Maxwell": "Overseas",
        "Mitchell Starc": "Overseas", "Pat Cummins": "Overseas"
    }

TEAM_COLORS = {
    "CSK": "#fdb813", "RCB": "#a61c22", "PBKS": "#ed1f24", "LSG": "#800020",
    "GT": "#252c33", "KKR": "#3a225d", "MI": "#004ba0", "DC": "#0078bc",
    "RR": "#ea1a85", "SRH": "#f26522", "RIVAL XI": "#475569"
}

if "game_state" not in st.session_state:
    st.session_state.game_state = {
        "teams": {name: {"owner": None, "picks": [], "time_left": 360, "skipped_turns": 0, "board_positions": {}} for name in TEAM_COLORS.keys()},
        "allowed_teams": list(TEAM_COLORS.keys())[:-1], 
        "order": [],
        "current_turn_index": 0,
        "is_started": False,
        "is_paused": False,
        "is_ended": False,
        "mode": "DRAFT", 
        "tournament_type": None, 
        "host_name": None,
        "chat_log": [],
        "ticker": "Waiting for host configuration to launch.",
        "ticker_color": "#1e88e5",
        "last_tick_time": time.time(),
        "users_logged_in": [],
        "t_round": 1,
        "t_match_index": 0,
        "t_matches": [], 
        "t_timer": 60.0,
        "t_timer_active": False,
        "gauntlet_queue": [],
        "current_king": None
    }

gs = st.session_state.game_state
current_time = time.time()

def advance_turn():
    gs["current_turn_index"] += 1
    if gs["current_turn_index"] >= len(gs["order"]):
        gs["ticker"] = "Draft Concluded! Host can now trigger simulation stages."
        gs["mode"] = "ENDED"
        return
    
    next_team = gs["order"][gs["current_turn_index"]]
    if not gs["teams"][next_team]["owner"]:
        gs["teams"][next_team]["skipped_turns"] += 1
        gs["chat_log"].append(("sys", "", f"{next_team} is currently vacant. Turn auto-skipped."))
        advance_turn()

if gs["mode"] == "DRAFT" and gs["is_started"] and not gs["is_paused"] and gs["order"] and gs["current_turn_index"] < len(gs["order"]):
    active_team = gs["order"][gs["current_turn_index"]]
    if gs["teams"][active_team]["owner"]:
        elapsed = current_time - gs["last_tick_time"]
        gs["teams"][active_team]["time_left"] = max(0, gs["teams"][active_team]["time_left"] - elapsed)
        if gs["teams"][active_team]["time_left"] <= 0:
            gs["chat_log"].append(("sys", "", f"{active_team} ran out of time! Skipping turn."))
            advance_turn()

if gs["mode"] == "TOURNAMENT" and gs["t_timer_active"]:
    elapsed = current_time - gs["last_tick_time"]
    gs["t_timer"] = max(0.0, gs["t_timer"] - elapsed)
    if gs["t_timer"] <= 0:
        gs["t_timer_active"] = False

gs["last_tick_time"] = current_time

if "my_username" not in st.session_state:
    st.markdown("<h3 style='text-align: center; color: #ffffff; font-weight:400;'>Lobby Entry</h3>", unsafe_allow_html=True)
    with st.form("identity_gate", clear_on_submit=True):
        chosen_user = st.text_input("Enter Username:", max_chars=12).strip()
        if st.form_submit_button("Enter"):
            if chosen_user:
                st.session_state["my_username"] = chosen_user
                st.rerun()
    st.stop()

user_name = st.session_state["my_username"]

if user_name not in gs["users_logged_in"]:
    gs["users_logged_in"].append(user_name)
    gs["chat_log"].append(("sys", "", f"{user_name} has entered the lobby."))

if gs["host_name"] is None:
    gs["host_name"] = user_name
    gs["chat_log"].append(("sys", "", f"{user_name} has been set as the room host."))

def build_simulation(selected_type, contenders):
    gs["mode"] = "TOURNAMENT"
    gs["tournament_type"] = selected_type
    
    if selected_type == "BRACKET":
        gs["t_matches"] = []
        for i in range(0, len(contenders), 2):
            if i+1 < len(contenders):
                m_item = {"t1": contenders[i], "t2": contenders[i+1], "votes": {}, "status": "VOTING"}
                for voter in ["Voter A", "Voter B", "Voter C", "Voter D", "Voter E"]:
                    m_item["votes"][voter] = random.choice([contenders[i], contenders[i+1]])
                gs["t_matches"].append(m_item)
            else:
                gs["t_matches"].append({"t1": contenders[i], "t2": None, "votes": {}, "status": "BYE"})
    else: 
        gs["current_king"] = contenders[0]
        gs["gauntlet_queue"] = contenders[1:]
        if gs["gauntlet_queue"]:
            next_challenger = gs["gauntlet_queue"].pop(0)
            m_item = {"t1": gs["current_king"], "t2": next_challenger, "votes": {}, "status": "VOTING"}
            for voter in ["Voter A", "Voter B", "Voter C", "Voter D", "Voter E"]:
                m_item["votes"][voter] = random.choice([gs["current_king"], next_challenger])
            gs["t_matches"] = [m_item]
            
    gs["t_timer"] = 60.0
    gs["t_timer_active"] = True

with st.sidebar:
    st.markdown(f"User: **{user_name}** | Host: **{gs['host_name']}**")
    
    if gs["host_name"] == user_name:
        st.markdown("---")
        st.markdown("### Host Control Deck")
        
        if gs["mode"] == "DRAFT":
            if not gs["is_started"]:
                team_keys_list = list(TEAM_COLORS.keys())[:-1]
                checked_teams = [t for t in team_keys_list if st.checkbox(t, value=True, key=f"sidebar_chk_{t}")]
                if st.button("Start Draft Sequence", use_container_width=True):
                    if checked_teams:
                        gs["allowed_teams"] = checked_teams
                        snake_order = []
                        for r in range(1, 13):
                            snake_order.extend(checked_teams if r % 2 != 0 else reversed(checked_teams))
                        gs["order"] = snake_order
                        gs["is_started"] = True
                        gs["ticker"] = "The Draft is Live!"
                        gs["chat_log"].append(("sys", "", "The Draft has officially started!"))
                        st.rerun()
            else:
                if st.button("Pause / Resume Clock", use_container_width=True):
                    gs["is_paused"] = not gs["is_paused"]
                    status_str = "PAUSED" if gs["is_paused"] else "RESUMED"
                    gs["chat_log"].append(("sys", "", f"**{status_str}**: Host altered countdown execution flow."))
                    st.rerun()

        if gs["mode"] in ["DRAFT", "ENDED"]:
            st.markdown("---")
            if gs["is_started"] and gs["mode"] == "DRAFT":
                if st.button("End Draft Immediately", use_container_width=True):
                    gs["mode"] = "ENDED"
                    gs["ticker"] = "Draft ended early by Host. Ready for Knockouts."
                    gs["chat_log"].append(("sys", "", "Host forced the draft phase to conclude."))
                    st.rerun()
            
            st.markdown("### Select Teams for Knockouts")
            selected_knockout_teams = []
            for t_name in gs["allowed_teams"]:
                if st.checkbox(f"Include {t_name}", value=False, key=f"ko_select_{t_name}"):
                    selected_knockout_teams.append(t_name)
                    
            sim_choice = st.radio("Simulation Infrastructure Tree Type:", ["Standard Bracket (2, 4, or 8 teams)", "Gauntlet Survival Matrix"])
            
            if "Standard" in sim_choice:
                count_ok = len(selected_knockout_teams) in [2, 4, 8]
                if not count_ok:
                    st.warning(f"Bracket mode requires exactly 2, 4, or 8 teams. Selected: {len(selected_knockout_teams)}")
                if st.button("Launch Knockout Phase", use_container_width=True, disabled=not count_ok):
                    build_simulation("BRACKET", selected_knockout_teams)
                    gs["chat_log"].append(("sys", "", f"**Tournament**: Host initialized BRACKET Arena with {len(selected_knockout_teams)} teams!"))
                    st.rerun()
            else:
                count_ok = len(selected_knockout_teams) >= 2
                if not count_ok:
                    st.warning("Gauntlet matrix requires at least 2 teams.")
                if st.button("Launch Gauntlet Phase", use_container_width=True, disabled=not count_ok):
                    build_simulation("GAUNTLET", selected_knockout_teams)
                    gs["chat_log"].append(("sys", "", f"**Tournament**: Host initialized GAUNTLET Arena with {len(selected_knockout_teams)} teams!"))
                    st.rerun()

        st.markdown("---")
        kick_target = st.selectbox("Kick Target:", options=[None] + list(gs["teams"].keys()))
        if kick_target and st.button("Execute Kick Action"):
            if gs["teams"][kick_target]["owner"]:
                kicked_user = gs["teams"][kick_target]["owner"]
                gs["chat_log"].append(("sys", "", f"Host removed {kicked_user} from {kick_target}."))
                gs["teams"][kick_target]["owner"] = None
                if kicked_user in gs["users_logged_in"]:
                    gs["users_logged_in"].remove(kicked_user)
                st.rerun()
                
        all_users = list(gs["users_logged_in"])
        new_h = st.selectbox("Migrate Host Crown:", options=[None] + [u for u in all_users if u != user_name])
        if new_h and st.button("Transfer Authorization"):
            gs["host_name"] = new_h
            gs["chat_log"].append(("sys", "", f"Host privileges passed to {new_h}."))
            st.rerun()

loaded_tabs = st.tabs(["Arena & Chat", "My Roster Design", "Global Spreadsheet Matrix"])
tab_arena, tab_my_squad, tab_all_squads = loaded_tabs

with tab_arena:
    current_active_team = gs["order"][gs["current_turn_index"]] if (gs["order"] and gs["current_turn_index"] < len(gs["order"])) else None
    display_color = TEAM_COLORS.get(current_active_team, "#1c232b") if (current_active_team and gs["mode"] == "DRAFT") else "#1e88e5"
    if gs["mode"] == "TOURNAMENT":
        display_color = "#1e3a8a"
        
    st.markdown(f"""
    <div style='background: linear-gradient(90deg, {display_color}, #090c0f); padding: 8px 16px; border-radius: 4px; margin-bottom: 12px;'>
        <span style='color: #ffffff; font-size: 14px; font-weight: 500;'>{gs['ticker']}</span>
    </div>
    """, unsafe_allow_html=True)

    col_left, col_right = st.columns([1, 1])
    
    with col_left:
        if gs["mode"] == "DRAFT":
            with st.popover("Franchise Access Control Menu", use_container_width=True):
                for t_name in gs["allowed_teams"]:
                    t_data = gs["teams"][t_name]
                    c_txt, c_btn = st.columns([2, 1])
                    c_txt.markdown(f"<span style='color:{TEAM_COLORS[t_name]}; font-weight:bold;'>{t_name}</span>: {t_data['owner'] if t_data['owner'] else 'Vacant'}", unsafe_allow_html=True)
                    if not t_data["owner"] and st.button("Claim", key=f"claim_{t_name}"):
                        t_data["owner"] = user_name
                        gs["chat_log"].append(("sys", "", f"{user_name} claimed franchise {t_name}"))
                        st.rerun()
                    elif t_data["owner"] == user_name and st.button("Leave", key=f"leave_{t_name}"):
                        t_data["owner"] = None
                        gs["chat_log"].append(("sys", "", f"{user_name} vacated franchise {t_name}"))
                        st.rerun()

            st.markdown("---")
            if gs["is_started"] and gs["current_turn_index"] < len(gs["order"]):
                current_team = gs["order"][gs["current_turn_index"]]
                current_data = gs["teams"][current_team]
                tmins, tsecs = int(current_data["time_left"] // 60), int(current_data["time_left"] % 60)
                
                st.markdown(f"**Current Action:** <span style='color:{TEAM_COLORS[current_team]}; font-weight:bold;'>{current_team}</span>", unsafe_allow_html=True)
                st.markdown(f"**Remaining Allocation:** `{tmins}m {tsecs}s` running down...")
                
                search_input = st.text_input("Query Player Database:", value="", key="main_search").strip()
                if len(search_input) >= 2:
                    filtered = [p for p in st.session_state.player_db.keys() if p.lower().startswith(search_input.lower())]
                    selected_player = st.selectbox("Matching Outputs:", options=["-- Select Player --"] + filtered)
                else:
                    st.caption("Input 2+ characters to query records database.")
                    selected_player = "-- Select Player --"
                    
                if user_name == current_data["owner"] and not gs["is_paused"] and selected_player != "-- Select Player --":
                    if st.button("Confirm Roster Selection Lock", use_container_width=True):
                        taken = any(selected_player in t["picks"] for t in gs["teams"].values())
                        if taken:
                            st.error("Roster conflict exception: targeted configuration item already claimed.")
                        else:
                            p_type = st.session_state.player_db[selected_player]
                            os_cnt = sum(1 for p in current_data["picks"] if st.session_state.player_db[p] == "Overseas")
                            if p_type == "Overseas" and os_cnt >= 4:
                                st.error("Overseas lineup threshold limit violation.")
                            else:
                                current_data["picks"].append(selected_player)
                                gs["ticker"] = f"📢 Last Pick: {current_team} -> {selected_player}"
                                gs["chat_log"].append(("sys", "", f"{current_team} drafted {selected_player} ({p_type})."))
                                if current_data["skipped_turns"] > 0:
                                    current_data["skipped_turns"] -= 1
                                else:
                                    advance_turn()
                                st.rerun()
            else:
                st.info("Draft has not started yet. Waiting for host configuration layout commands.")

        elif gs["mode"] == "ENDED":
            st.info("The draft timeline has safely concluded. Select teams on the sidebar and launch the simulation stage.")

        elif gs["mode"] == "TOURNAMENT":
            st.markdown(f"### ⚔️ Battle Arena ({gs['tournament_type']} Mode)")
            st.markdown(f"⏱️ **Voting Window Timer Remaining:** `{int(gs['t_timer'])}s`")
            
            if gs["t_matches"]:
                match = gs["t_matches"][gs["t_match_index"]]
                
                if match["status"] == "BYE":
                    st.success(f"🎉 {match['t1']} has received an automatic structural round advancement pass.")
                    if gs["host_name"] == user_name and st.button("Advance Seeding Loop"):
                        match["status"] = "RESOLVED"
                        match["winner"] = match["t1"]
                        st.rerun()
                else:
                    t1, t2 = match["t1"], match["t2"]
                    t1_votes = [u for u, choice in match["votes"].items() if choice == t1]
                    t2_votes = [u for u, choice in match["votes"].items() if choice == t2]
                    
                    st.markdown(f"""
                    <div class='matchup-container'>
                        <table style='width:100%; border:none; text-align:center;'>
                            <tr>
                                <td style='width:45%; font-size:18px; font-weight:bold; color:{TEAM_COLORS[t1]};'>{t1}</td>
                                <td style='width:10%; font-size:14px; color:#78909c;'>VS</td>
                                <td style='width:45%; font-size:18px; font-weight:bold; color:{TEAM_COLORS[t2]};'>{t2}</td>
                            </tr>
                        </table>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    v_col1, v_col2 = st.columns(2)
                    with v_col1:
                        if st.button(f"Vote for {t1}", use_container_width=True, disabled=not gs["t_timer_active"]):
                            match["votes"][user_name] = t1
                            gs["chat_log"].append(("sys", "", f"{user_name} voted for {t1}."))
                            st.rerun()
                        
                        st.markdown("**Ballots:** " + ("".join([f"<span class='voter-tag'>{v}</span>" for v in t1_votes]) if t1_votes else "*No votes*"), unsafe_allow_html=True)
                        st.markdown("---")
                        st.markdown(f"**{t1} Confirmed Positions Matrix:**")
                        for s in range(1, 13):
                            p_name = gs["teams"][t1]["board_positions"].get(f"Slot {s}", "*Empty Position Field*")
                            st.write(f"Slot {s}: **{p_name}**")
                            
                    with v_col2:
                        if st.button(f"Vote for {t2}", use_container_width=True, disabled=not gs["t_timer_active"]):
                            match["votes"][user_name] = t2
                            gs["chat_log"].append(("sys", "", f"{user_name} voted for {t2}."))
                            st.rerun()
                            
                        st.markdown("**Ballots:** " + ("".join([f"<span class='voter-tag'>{v}</span>" for v in t2_votes]) if t2_votes else "*No votes*"), unsafe_allow_html=True)
                        st.markdown("---")
                        st.markdown(f"**{t2} Confirmed Positions Matrix:**")
                        for s in range(1, 13):
                            p_name = gs["teams"][t2]["board_positions"].get(f"Slot {s}", "*Empty Position Field*")
                            st.write(f"Slot {s}: **{p_name}**")

                    st.markdown("---")
                    if gs["host_name"] == user_name:
                        if st.button("Finalize Vote Count & Advance", use_container_width=True):
                            winner = t1 if len(t1_votes) >= len(t2_votes) else t2
       
