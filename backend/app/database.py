import sqlite3
from app.config import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS venues (
            venue_id TEXT PRIMARY KEY,
            venue_name TEXT NOT NULL,
            campus_zone TEXT NOT NULL,
            landmark TEXT NOT NULL,
            map_url TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            event_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            objectives TEXT NOT NULL,
            rules TEXT NOT NULL,
            eligibility TEXT NOT NULL,
            participation_type TEXT NOT NULL,
            team_size TEXT NOT NULL,
            registration_fee TEXT NOT NULL DEFAULT 'Check Official Portal',
            venue_id TEXT,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
        );

        CREATE TABLE IF NOT EXISTS schedules (
            schedule_id TEXT PRIMARY KEY,
            event_id TEXT NOT NULL,
            venue_id TEXT NOT NULL,
            festival_day TEXT NOT NULL,
            event_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (event_id) REFERENCES events(event_id),
            FOREIGN KEY (venue_id) REFERENCES venues(venue_id)
        );

        CREATE TABLE IF NOT EXISTS stalls (
            stall_id TEXT PRIMARY KEY,
            stall_number TEXT NOT NULL,
            stall_name TEXT NOT NULL,
            category TEXT NOT NULL,
            listed_items TEXT NOT NULL,
            campus_zone TEXT NOT NULL,
            landmark TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS registration (
            reg_id TEXT PRIMARY KEY,
            event_id TEXT NOT NULL,
            procedure TEXT NOT NULL,
            checklist TEXT NOT NULL,
            deadline TEXT NOT NULL,
            fee TEXT NOT NULL,
            official_url TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (event_id) REFERENCES events(event_id)
        );

        CREATE TABLE IF NOT EXISTS faqs (
            faq_id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS help_contacts (
            contact_id TEXT PRIMARY KEY,
            service_name TEXT NOT NULL,
            location TEXT NOT NULL,
            contact_details TEXT NOT NULL,
            availability TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Confirmed',
            last_updated TEXT NOT NULL,
            source TEXT NOT NULL,
            is_sample_data INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            query_text TEXT NOT NULL,
            detected_intent TEXT NOT NULL,
            tool_used TEXT NOT NULL,
            retrieval_source TEXT NOT NULL,
            status TEXT NOT NULL,
            latency_ms REAL NOT NULL,
            cache_hit INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS sync_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            source_name TEXT NOT NULL,
            imported_count INTEGER NOT NULL,
            rejected_count INTEGER NOT NULL,
            status TEXT NOT NULL,
            details TEXT NOT NULL
        );
        """
    )

    existing = cur.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    if existing == 0:
        _seed_portal_data(cur)

    conn.commit()
    conn.close()


def _seed_portal_data(cur: sqlite3.Cursor) -> None:
    ts = "2026-12-08 16:00"
    portal_src = "colours.adityauniversity.in (screenshots, 8 Dec 2026)"
    demo_src = "[SAMPLE DEMO DATA] COLOURS 2027 Demonstration Dataset"

    # 1. All 19 Exact Venues from colours.adityauniversity.in
    venues = [
        ("VEN-RTB-006", "Ratan Tata Bhavan - Seminar Hall - Room: 006", "Ratan Tata Bhavan (Ground Floor)", "Seminar Hall Room 006, Ratan Tata Bhavan, Aditya University", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("VEN-VB-011", "Visweswaraya Bhavan - Seminar Hall - Room: 011", "Visweswaraya Bhavan (Ground Floor)", "Seminar Hall Room 011, Visweswaraya Bhavan, Aditya University", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("VEN-RB-005", "Ramanujan Bhavan - Seminar Hall - Room: 005", "Ramanujan Bhavan (Ground Floor)", "Seminar Hall Room 005, Ramanujan Bhavan, Aditya University", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("VEN-CB-208", "Cotton Bhavan - Seminar Hall - Room: 208", "Cotton Bhavan (Second Floor)", "Seminar Hall Room 208, Cotton Bhavan, Aditya University", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("VEN-KLB", "KLB Ground", "Main Sports Complex", "KLB Ground, Aditya University Campus", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Sports Committee", 0),
        ("VEN-BPD", "BPD Ground", "South Sports Complex", "BPD Ground, Aditya University Campus", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Sports Committee", 0),
        ("VEN-TOWER", "Tower Ground (In Between CV Raman Bhavan & Ramanujan Bhavan)", "Central Academic Courtyard", "Tower Ground located between CV Raman Bhavan and Ramanujan Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("VEN-CVR-005", "CV Raman Bhavan - Ground Floor - Room: 005", "CV Raman Bhavan (Ground Floor)", "Room 005, Ground Floor, CV Raman Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Sports Committee", 0),
        ("VEN-BH", "Boys Hostel", "Residential Zone", "Boys Hostel Indoor Badminton Courts, Aditya University", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Sports Committee", 0),
        ("VEN-CVR-009", "CV Raman Bhavan - Ground Floor - Room: 009", "CV Raman Bhavan (Ground Floor)", "Room 009, Ground Floor, CV Raman Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Sports Committee", 0),
        ("VEN-RTB-210", "Ratan Tata Bhavan - Second Floor - Room: 210", "Ratan Tata Bhavan (Second Floor)", "Room 210, Second Floor, Ratan Tata Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-KLR-406", "K L Rao Bhavan - Fourth Floor - Room: 406", "K L Rao Bhavan (Fourth Floor)", "Room 406, Fourth Floor, K L Rao Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-SOP-19", "School of Pharmacy - Seminar Hall - Room: 19", "School of Pharmacy", "Seminar Hall Room 19, School of Pharmacy", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-RTB-212", "Ratan Tata Bhavan - Second Floor - Room: 212", "Ratan Tata Bhavan (Second Floor)", "Room 212, Second Floor, Ratan Tata Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-RTB-411", "Ratan Tata Bhavan - Seminar Hall - Room: 411", "Ratan Tata Bhavan (Fourth Floor)", "Seminar Hall Room 411, Ratan Tata Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-RB-101", "Ramanujan Bhavan - First Floor - Room: 101", "Ramanujan Bhavan (First Floor)", "Room 101, First Floor, Ramanujan Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-RB-111", "Ramanujan Bhavan - First Floor - Room: 111", "Ramanujan Bhavan (First Floor)", "Room 111, First Floor, Ramanujan Bhavan", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, portal_src, "Creo Committee", 0),
        ("VEN-FETE", "Central Fete Avenue", "Fete & Bazaar Zone", "[SAMPLE DEMO DATA] Main Fete Avenue & Food Plaza", "https://maps.google.com/?q=Aditya+University+Surampalem", "Confirmed", ts, demo_src, "Fete Committee", 1),
    ]
    venues = [(v[0], v[1], v[2], "Landmark not yet provided", "") + v[5:] if v[9] == 0 else (v[0], v[1], v[2], v[3], "") + v[5:] for v in venues]
    cur.executemany("INSERT INTO venues VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", venues)

    # 2. All 32 Official Events from colours.adityauniversity.in + 1 Pending draft for exclusion verification
    events = [
        # Culturals (10)
        ("EVT-01", "Dance Duet", "Culturals", "Duet dance performance across classical, western, folk, or hip-hop styles.", "Showcase synchronized duet choreography.", "Check official event rules on colours.adityauniversity.in. Carry physical college ID.", "Valid college ID card mandatory.", "Team", "Team (2)", "₹600/-", "VEN-RTB-006", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-02", "Dance (Classical - Group)", "Culturals", "Group classical dance competition celebrating Indian classical dance traditions.", "Promote classical performing arts.", "Team size 3 to 15 members. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Team", "Team (3-15)", "₹1000/-", "VEN-RTB-006", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-03", "Dance (Classical - Solo)", "Culturals", "Solo classical dance competition.", "Celebrate solo classical dance artistry.", "Solo entry. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Solo", "Solo", "₹300/-", "VEN-RTB-006", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-04", "Dance (Western/Folk/Hiphop - Solo)", "Culturals", "Solo dance competition covering Western, Folk, and Hip-Hop styles.", "Encourage individual dance expression across genres.", "Solo entry. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Solo", "Solo", "₹300/-", "VEN-VB-011", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-05", "Dance (Western/Folk/Hiphop - Group)", "Culturals", "Group dance competition covering Western, Folk, and Hip-Hop choreography.", "Foster high-energy team dance performances.", "Team size 3 to 15 members. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Team", "Team (3-15)", "₹1000/-", "VEN-VB-011", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-06", "Instrumental (Group)", "Culturals", "Group instrumental music performance.", "Showcase ensemble musical harmony.", "Team size 3 to 15 members. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Team", "Team (3-15)", "₹1000/-", "VEN-RB-005", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-07", "Instrumental (Solo)", "Culturals", "Solo instrumental music competition.", "Highlight individual instrumental mastery.", "Solo entry. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Solo", "Solo", "₹300/-", "VEN-RB-005", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-08", "Singing (Group)", "Culturals", "Group vocal singing competition.", "Celebrate vocal harmony and group arrangement.", "Team size 3 to 15 members. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Team", "Team (3-15)", "₹1000/-", "VEN-CB-208", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-09", "Singing (Solo)", "Culturals", "Solo vocal singing competition.", "Showcase solo vocal talent.", "Solo entry. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Solo", "Solo", "₹300/-", "VEN-RB-005", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),
        ("EVT-10", "Skit or Drama", "Culturals", "Theatrical skit, mime, and stage play competition.", "Encourage dramatic storytelling and stagecraft.", "Team size 3 to 15 members. Check full rules on colours.adityauniversity.in.", "Valid college ID card mandatory.", "Team", "Team (3-15)", "₹1000/-", "VEN-CB-208", "Confirmed", ts, portal_src, "Dr. N Ram Babu", 0),

        # Sports & Games (13)
        ("EVT-11", "Running", "Sports", "Track running events: 100m, 200m, 400m, 800m, 1500m & 5km Marathon.", "Promote track athletics and endurance.", "Solo entry. Standard athletics rules apply.", "Valid college ID & sports attire mandatory.", "Solo", "Solo", "₹200/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-12", "Relay", "Sports", "Team track relay events: 4x100m & 4x400m.", "Build team speed and baton coordination.", "Team of 4 participants. Standard athletics rules apply.", "Valid college ID & sports attire mandatory.", "Team", "Team (4)", "₹300/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-13", "Jumping & Throwing", "Sports", "Field athletics covering Long Jump, High Jump, Triple Jump, Shotput & Discus Throw.", "Showcase field strength and agility.", "Solo entry. Standard field event rules apply.", "Valid college ID & sports attire mandatory.", "Solo", "Solo", "₹200/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-14", "Football", "Sports", "Inter-collegiate football tournament.", "Promote team sportsmanship and competitive football.", "Team of 16 players. Standard tournament rules apply.", "Valid college ID mandatory.", "Team", "Team (16)", "₹1000/-", "VEN-BPD", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-15", "Volleyball", "Sports", "Inter-collegiate volleyball tournament.", "Foster team coordination and court agility.", "Team of 12 players. Standard court rules apply.", "Valid college ID mandatory.", "Team", "Team (12)", "₹1000/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-16", "Basketball", "Sports", "Inter-collegiate basketball tournament (Men & Women categories).", "Promote competitive collegiate basketball.", "Team of 12 players. Male: ₹1000/- | Female: ₹700/-.", "Valid college ID mandatory.", "Team", "Team (12)", "Male: ₹1000/- | Female: ₹700/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-17", "Kabaddi", "Sports", "Inter-collegiate Kabaddi tournament (Men & Women categories).", "Celebrate traditional Indian contact sport.", "Team of 12 players. Male: ₹1000/- | Female: ₹700/-.", "Valid college ID mandatory.", "Team", "Team (12)", "Male: ₹1000/- | Female: ₹700/-", "VEN-TOWER", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-18", "Kho-Kho", "Sports", "Inter-collegiate Kho-Kho tournament (Men & Women categories).", "Promote speed, strategy, and traditional field sport.", "Team of 12 players. Male: ₹1000/- | Female: ₹700/-.", "Valid college ID mandatory.", "Team", "Team (12)", "Male: ₹1000/- | Female: ₹700/-", "VEN-TOWER", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-19", "Throwball", "Sports", "Inter-collegiate Throwball tournament.", "Encourage team court play.", "Team of 12 players.", "Valid college ID mandatory.", "Team", "Team (12)", "₹700/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-20", "Table Tennis Singles", "Sports", "Singles Table Tennis competition (Men & Women).", "Showcase reflexes and indoor racquet skill.", "Solo entry.", "Valid college ID mandatory.", "Solo", "Solo", "₹200/-", "VEN-CVR-005", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-21", "Shuttle Badminton Singles", "Sports", "Singles Shuttle Badminton competition.", "Promote agility and indoor racquet competition.", "Solo entry.", "Valid college ID & non-marking shoes recommended.", "Solo", "Solo", "₹200/-", "VEN-BH", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-22", "Tennikoit Singles (Women)", "Sports", "Women's singles Tennikoit competition.", "Encourage women's athletics and ring tennis.", "Solo entry (Women).", "Valid college ID mandatory.", "Solo", "Solo", "₹200/-", "VEN-KLB", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),
        ("EVT-23", "Chess", "Sports", "Singles Chess tournament (Men & Women).", "Promote strategic thinking and board mastery.", "Solo entry. Standard tournament rules apply.", "Valid college ID mandatory.", "Solo", "Solo", "₹200/-", "VEN-CVR-009", "Confirmed", ts, portal_src, "Dr. N Ravi", 0),

        # Creo Events (9)
        ("EVT-24", "Spot Photography", "Creo", "On-campus spot photography and clicks challenge.", "Capture authentic moments of COLOURS 2027.", "Team of 1-2 members. Unedited original captures required.", "Valid college ID mandatory.", "Team", "Team (1-2)", "₹300/-", "VEN-RTB-210", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-25", "Spot Painting", "Creo", "Live on-the-spot fine arts painting competition.", "Encourage visual creativity and live illustration.", "Solo entry.", "Valid college ID mandatory.", "Solo", "Solo", "₹200/-", "VEN-KLR-406", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-26", "Rangoli", "Creo", "Traditional and thematic floor art Rangoli competition.", "Celebrate fine arts and cultural patterns.", "Team of 1-2 members.", "Valid college ID mandatory.", "Team", "Team (1-2)", "₹300/-", "VEN-TOWER", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-27", "Fashion Show", "Creo", "Modern and ethnic theme fashion walk.", "Showcase style, confidence, and creative themes.", "Solo entry.", "Valid college ID mandatory.", "Solo", "Solo", "₹200/-", "VEN-SOP-19", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-28", "Sahityam", "Creo", "Literary arts and creative writing/recitation competition.", "Promote literary expression.", "Solo entry.", "Valid college ID mandatory.", "Solo", "Solo", "₹100/-", "VEN-RTB-212", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-29", "Dumb Charades", "Creo", "Team non-verbal acting and movie/word guessing challenge.", "Foster quick thinking and team synergy.", "Team of 2-4 members.", "Valid college ID mandatory.", "Team", "Team (2-4)", "₹400/-", "VEN-RTB-411", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-30", "Treasure Hunt", "Creo", "Campus-wide clue solving and mystery trail.", "Encourage teamwork and analytical clue hunting.", "Team of 3-4 members.", "Valid college ID mandatory.", "Team", "Team (3-4)", "₹500/-", "VEN-RB-101", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-31", "Mehandi", "Creo", "Intricate henna/mehandi design competition.", "Celebrate traditional hand art.", "Solo entry.", "Valid college ID mandatory.", "Solo", "Solo", "₹200/-", "VEN-RB-111", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),
        ("EVT-32", "Movie Making", "Creo", "Short film and movie making showcase.", "Encourage student filmmaking and storytelling.", "Team of 1-3 members.", "Valid college ID mandatory.", "Team", "Team (1-3)", "₹500/-", "VEN-RTB-210", "Confirmed", ts, portal_src, "Dr. B Srinivas", 0),

        # Unconfirmed Draft Event (Must be excluded from all public queries)
        ("EVT-999", "Unconfirmed Drone Light Show", "Creo", "Tentative evening show awaiting final clearance.", "Draft", "Draft", "Pending", "Solo", "Solo", "TBD", "VEN-KLB", "Pending", ts, demo_src, "Draft User", 1),
    ]
    extra = {"EVT-11": " Distances: 100m, 200m, 400m, 800m, 1500m and 5km Marathon.",
             "EVT-12": " Relays: 4x100m and 4x400m.",
             "EVT-13": " Long, High and Triple Jump, Shotput and Discus Throw."}
    unpublished = "Not published yet. Check the event page on the official website."
    events = [e[:3] + (f"{e[1]} ({e[2]}), {e[8]}." + extra.get(e[0], ""), unpublished, unpublished, unpublished) + e[7:] if e[15] == 0 else e for e in events]
    cur.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", events)

    # 3. Sample Demo Schedules (Clearly labeled [SAMPLE DEMO DATA] until exact clock slots are published on website)
    schedules = [
        ("SCH-01", "EVT-11", "VEN-KLB", "Day 1", "2027-01-07", "09:30", "11:30", "Confirmed", ts, demo_src, "Sports Coordinator", 1),
        ("SCH-02", "EVT-24", "VEN-RTB-210", "Day 1", "2027-01-07", "10:30", "13:30", "Confirmed", ts, demo_src, "Creo Coordinator", 1),
        ("SCH-03", "EVT-01", "VEN-RTB-006", "Day 1", "2027-01-07", "14:00", "17:00", "Confirmed", ts, demo_src, "Cultural Coordinator", 1),
        ("SCH-04", "EVT-09", "VEN-RB-005", "Day 2", "2027-01-08", "10:00", "13:00", "Confirmed", ts, demo_src, "Cultural Coordinator", 1),
        ("SCH-05", "EVT-17", "VEN-TOWER", "Day 2", "2027-01-08", "09:30", "13:30", "Confirmed", ts, demo_src, "Sports Coordinator", 1),
        ("SCH-06", "EVT-30", "VEN-RB-101", "Day 3", "2027-01-09", "10:00", "13:00", "Confirmed", ts, demo_src, "Creo Coordinator", 1),
        ("SCH-999", "EVT-999", "VEN-KLB", "Day 3", "2027-01-09", "19:00", "20:00", "Pending", ts, demo_src, "Draft User", 1),
    ]
    # SAMPLE timings for every other event, so the planner and clash check can be demonstrated
    timed = {row[1] for row in schedules}
    hours = [("09:00", "11:00"), ("11:30", "13:30"), ("14:00", "16:00")]
    for n, event in enumerate([e for e in events if e[11] == "Confirmed" and e[0] not in timed]):
        day = n % 3
        start, end = hours[(n // 3) % 3]
        schedules.append((f"SCH-{n + 7:02d}", event[0], event[10], f"Day {day + 1}", f"2027-01-0{day + 7}", start, end,
                          "Confirmed", ts, demo_src, "Sample data", 1))
    cur.executemany("INSERT INTO schedules VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", schedules)

    # 4. Static Fete Stall Directory ([SAMPLE DEMO DATA] aligned with Fete categories on website)
    # 150 SAMPLE stalls. Biryani and ice cream numbers follow the project owner's example.
    biryani, ice_cream = {3, 42, 63, 88, 121}, {2, 58, 66}
    others = [
        ("Tiffins", "Food", "Dosa, Idli, Vada"), ("Chaat", "Food", "Pani Puri, Samosa Chaat"),
        ("Chinese", "Food", "Noodles, Fried Rice, Manchurian"), ("Juice", "Beverages", "Fresh Juices, Lime Soda"),
        ("Coffee", "Beverages", "Cold Coffee, Tea, Milkshakes"), ("Games", "Entertainment", "Ring Toss, Carnival Games"),
        ("VR", "Entertainment", "VR Headset Games"), ("Handicrafts", "Bazaar", "Handicrafts, Keychains"),
        ("Fashion", "Bazaar", "Jewellery, Accessories, T-shirts"),
    ]
    stalls = []
    for n in range(1, 151):
        if n in biryani:
            kind, cat, items = "Biryani", "Food", "Chicken Biryani, Veg Biryani"
        elif n in ice_cream:
            kind, cat, items = "Ice Cream", "Food", "Ice Cream, Kulfi"
        else:
            kind, cat, items = others[n % len(others)]
        stalls.append((f"STL-{n:03d}", f"Stall {n}", f"Sample {kind} Stall", cat, items, "Fete zone (sample)",
                       "Exact spot not yet provided", "Confirmed", ts, demo_src, "Sample data", 1))
    cur.executemany("INSERT INTO stalls VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", stalls)

    # 5. Registration Records for all 32 Events (Fees & Participation synced from colours.adityauniversity.in)
    registrations = []
    for idx, ev in enumerate(events[:32], start=1):
        eid, ename, _, _, _, _, _, ptype, tsize, fee, _, _, _, _, _, _ = ev
        registrations.append((
            f"REG-{idx:02d}",
            eid,
            f"Open https://colours.adityauniversity.in/, choose '{ename}' and follow the registration steps.",
            f"Participation: {tsize} | Fee: {fee}",
            "Not published yet",
            fee,
            "https://colours.adityauniversity.in/",
            "Confirmed",
            ts,
            portal_src,
            "Organizing Committee",
            0,
        ))
    cur.executemany("INSERT INTO registration VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", registrations)

    # 6. Confirmed FAQs
    faqs = [
        ("FAQ-01", "What are the dates and venue for COLOURS 2027?", "COLOURS 2027 is hosted at Aditya University, Surampalem on January 7–9, 2027 across four arenas: Culturals, Sports & Games, Creo Events, and Fete.", "General", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("FAQ-02", "What is there at the Fete?", "Multi-cuisine food stalls, carnival and fun games, youth flea market, live band and DJ, open mic and VR.", "Fete", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("FAQ-03", "Who are the Faculty Coordinators for the four arenas?", "Culturals: Dr. N Ram Babu (8473917384) | Sports & Games: Dr. N Ravi (9912393905) | Creo Events: Dr. B Srinivas (9866732745) | Fete: Mr. J D Venkatesh (7036266661).", "Contacts", "Confirmed", ts, portal_src, "Organizing Committee", 0),
        ("FAQ-04", "Can CHROMA submit my registration or collect fees?", "No. CHROMA 2027 is strictly read-only. Please use the official website https://colours.adityauniversity.in/ for registration and fee details.", "Registration", "Confirmed", ts, portal_src, "Organizing Committee", 0),
    ]
    cur.executemany("INSERT INTO faqs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", faqs)

    # 7. Verified Arena Faculty Coordinators (Official Portal) + Campus Help Contacts ([SAMPLE DEMO DATA])
    contacts = [
        ("EMG-01", "Culturals Arena Coordinator — Dr. N Ram Babu", "Culturals Venues (Ratan Tata, Visweswaraya, Ramanujan & Cotton Bhavans)", "8473917384", "Festival Hours", "Confirmed", ts, portal_src, 0),
        ("EMG-02", "Sports & Games Arena Coordinator — Dr. N Ravi", "Sports Venues (KLB Ground, BPD Ground, Tower Ground, CV Raman Bhavan & Boys Hostel)", "9912393905", "Festival Hours", "Confirmed", ts, portal_src, 0),
        ("EMG-03", "Creo Arena Coordinator — Dr. B Srinivas", "Creo Venues (Ratan Tata, K L Rao, Ramanujan Bhavans, School of Pharmacy & Tower Ground)", "9866732745", "Festival Hours", "Confirmed", ts, portal_src, 0),
        ("EMG-04", "Fete Arena Coordinator — Mr. J D Venkatesh", "Fete, Cuisine, Bazaar & Entertainment Zones", "7036266661", "Festival Hours", "Confirmed", ts, portal_src, 0),
        ("EMG-05", "Medical / First Aid", "Location awaiting confirmation", "Number awaiting confirmation", "To be confirmed", "Confirmed", ts, demo_src, 1),
        ("EMG-06", "Security and Lost and Found", "Location awaiting confirmation", "Number awaiting confirmation", "To be confirmed", "Confirmed", ts, demo_src, 1),
    ]
    cur.executemany("INSERT INTO help_contacts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", contacts)

    cur.execute(
        "INSERT INTO sync_logs (timestamp, source_name, imported_count, rejected_count, status, details) VALUES (?, ?, ?, ?, ?, ?)",
        (ts, "colours.adityauniversity.in Portal Sync + Demo Schedules", 32, 1, "Success", "Loaded 32 events and fees typed from website screenshots; sample schedules and stalls, and 4 Arena Faculty Coordinators; excluded 1 Pending draft."),
    )