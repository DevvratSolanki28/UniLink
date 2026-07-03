#!/usr/bin/env python
"""Build a rich Reddit-style demo world for UniLink."""

import html
import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models import (
    ChatMessage,
    ChatRoom,
    Comment,
    CommentVote,
    Community,
    CommunityFollow,
    CommunityMember,
    Notification,
    Post,
    PostVote,
    Resource,
    SavedPost,
    User,
    UserFollow,
)


def utcnow():
    return datetime.now(timezone.utc)


PALETTES = [
    ("#ff4500", "#ffb000"),
    ("#0079d3", "#46d5ff"),
    ("#16a34a", "#a3e635"),
    ("#8b5cf6", "#ec4899"),
    ("#0f766e", "#2dd4bf"),
    ("#dc2626", "#fb7185"),
    ("#2563eb", "#94a3b8"),
    ("#7c2d12", "#f97316"),
]


def write_avatar(folder, username, display_name, index):
    os.makedirs(folder, exist_ok=True)
    initials = "".join(part[0] for part in display_name.split()[:2]).upper()
    first, second = PALETTES[index % len(PALETTES)]
    filename = f"{username}.svg"
    path = os.path.join(folder, filename)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{first}"/><stop offset="1" stop-color="{second}"/></linearGradient></defs>
<rect width="240" height="240" rx="120" fill="url(#g)"/>
<circle cx="184" cy="54" r="42" fill="rgba(255,255,255,.18)"/>
<circle cx="52" cy="190" r="56" fill="rgba(0,0,0,.12)"/>
<text x="120" y="139" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="72" font-weight="800" fill="#fff">{html.escape(initials)}</text>
</svg>"""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(svg)
    return filename


def add_user(app, data, index):
    user = User(
        username=data["username"],
        email=f'{data["username"]}@UniLink.local',
        role=data.get("role", "user"),
        bio=data["bio"],
        reputation=data["reputation"],
        is_verified=True,
        is_active=True,
        created_at=data["created_at"],
    )
    user.avatar = write_avatar(app.config["AVATAR_FOLDER"], data["username"], data["name"], index)
    user.set_password(data["password"])
    db.session.add(user)
    return user


def seed_demo_data():
    app = create_app("development")
    now = utcnow()

    with app.app_context():
        print("Clearing existing database...")
        db.drop_all()
        db.create_all()

        print("Creating users with generated profile pictures...")
        user_rows = [
            ("admin", "Avery Admin", "Admin123", "admin", 68200, "UniLink administrator. Reviews reports, platform health, and demo data quality.", 950),
            ("alice", "Alice Morgan", "Alice123", "user", 12600, "Demo member account for quick sign-in and everyday platform testing.", 720),
            ("bob", "Bob Taylor", "Bob123", "user", 9400, "Demo member account for checking posts, comments, reactions, and resources.", 690),
            ("charlie", "Charlie Reed", "Charlie123", "user", 22100, "Demo member account for testing everyday community flows.", 820),
            ("diana", "Diana Foster", "Diana123", "user", 10100, "Demo member account for exploring communities, saved posts, and messages.", 640),
            ("mira", "Mira Patel", "Mira123", "user", 31450, "Active member. Keeps discussions useful, sourced, and kind.", 760),
            ("alex", "Alex Carter", "Alex123", "user", 5480, "Curious member using UniLink for groups, projects, food, travel, and advice.", 430),
            ("rhea", "Rhea Nair", "Rhea123", "user", 18400, "Software learner, mentor, and debugging-thread regular.", 620),
            ("sam", "Sam Rivera", "Sam123", "user", 15110, "Maker, repair hobbyist, and clear build-log enthusiast.", 590),
            ("priya", "Priya Shah", "Priya123", "user", 17600, "Meal prep realist. Believes sauces and texture save leftovers.", 510),
            ("lee", "Lee Morgan", "Lee123", "user", 12920, "Budget traveler sharing route plans, packing lists, and food finds.", 380),
            ("nina", "Nina Brooks", "Nina123", "user", 11040, "Book club host, careful reviewer, and note-taking nerd.", 350),
            ("omar", "Omar Khan", "Omar123", "user", 9960, "Games, handhelds, co-op nights, and patch-note debates.", 280),
            ("zoe", "Zoe Kim", "Zoe123", "user", 9210, "Low-pressure fitness and mental health routines for busy people.", 240),
            ("maya", "Maya Chen", "Maya123", "user", 8300, "Designer posting portfolio critique and visual inspiration.", 210),
            ("devon", "Devon Miles", "Devon123", "user", 14880, "Personal finance mentor focused on practical budgets and tradeoffs.", 470),
            ("hana", "Hana Sato", "Hana123", "user", 7600, "Street photography, portraits, and camera settings explained simply.", 180),
            ("noah", "Noah Green", "Noah123", "user", 6900, "Playlist builder, guitarist, and small-gig scout.", 160),
            ("tariq", "Tariq Ali", "Tariq123", "user", 13250, "News reader who prefers source documents and context over outrage.", 330),
            ("emma", "Emma Wright", "Emma123", "user", 15820, "Career center volunteer sharing resume, interview, and internship advice.", 410),
            ("liam", "Liam Stone", "Liam123", "user", 7300, "Housing tips, roommate agreements, and moving checklists.", 220),
            ("sofia", "Sofia Garcia", "Sofia123", "user", 8800, "Groups, events, volunteering, and weekend plans.", 190),
        ]

        users = {}
        for index, (username, name, password, role, reputation, bio, age_days) in enumerate(user_rows):
            users[username] = add_user(app, {
                "username": username,
                "name": name,
                "password": password,
                "role": role,
                "reputation": reputation,
                "bio": bio,
                "created_at": now - timedelta(days=age_days),
            }, index)
        db.session.commit()

        print("Creating Reddit-like communities across many interests...")
        community_rows = [
            ("AskAnything", "askanything", "Ask anything: projects, relationships, routines, food, tech, and life decisions.", "mira"),
            ("Community Life", "communitylife", "Events, groups, traditions, local tips, and everyday member stories.", "sofia"),
            ("Computer Science", "computerscience", "Programming, algorithms, projects, debugging, internships, and CS study plans.", "rhea"),
            ("Career Advice", "careeradvice", "Resumes, interviews, internships, portfolios, referrals, and early-career choices.", "emma"),
            ("Study Methods", "studymethods", "Notes, exam prep, focus systems, spaced repetition, and realistic study routines.", "nina"),
            ("Personal Finance", "personalfinance", "Budgeting, rent, savings, debt, part-time jobs, and money decisions.", "devon"),
            ("Housing", "housing", "Roommates, leases, deposits, moving, utilities, and apartment survival tips.", "liam"),
            ("Mental Health", "mentalhealth", "Supportive routines, burnout recovery, stress management, and asking for help.", "zoe"),
            ("Fitness", "fitness", "Beginner plans, gym confidence, recovery, walking, strength, and habit building.", "zoe"),
            ("Cooking", "cooking", "Cheap meals, meal prep, kitchen questions, recipes, and food wins.", "priya"),
            ("Gaming", "gaming", "Recommendations, setups, patches, co-op nights, esports, and game design.", "omar"),
            ("Movies", "movies", "Reviews, comfort films, watch parties, trailers, and spoiler-safe discussions.", "alex"),
            ("Books", "books", "Book clubs, reading lists, reviews, annotations, and author discussions.", "nina"),
            ("Technology", "technology", "Gadgets, privacy, software, AI, creator workflows, and tech news.", "rhea"),
            ("DIY Projects", "diy", "Repairs, home builds, tools, 3D printing, woodworking, and maker logs.", "sam"),
            ("Photography", "photography", "Street shots, portraits, camera settings, editing, and photo walks.", "hana"),
            ("Music", "music", "Playlists, practice, gear, local gigs, and music discovery.", "noah"),
            ("Travel", "travel", "Budget trips, itineraries, hostels, packing, transit, and study-abroad notes.", "lee"),
            ("World News", "worldnews", "Major stories, context, source-checking, and respectful global discussion.", "tariq"),
            ("Startup Lab", "startuplab", "Early-stage startups, product ideas, customer discovery, and launch feedback.", "maya"),
            ("Memes", "memes", "Community jokes, light chaos, and low-stakes laughs.", "alex"),
        ]

        communities = {}
        for index, (name, slug, description, creator) in enumerate(community_rows):
            community = Community(
                name=name,
                slug=slug,
                description=description,
                creator_id=users[creator].id,
                created_at=now - timedelta(days=620 - index * 17),
            )
            db.session.add(community)
            communities[slug] = community
        db.session.commit()

        for index, community in enumerate(communities.values()):
            for user_index, user in enumerate(users.values()):
                should_join = user.role == "admin" or user.id == community.creator_id or (user_index + index) % 3 != 0
                if should_join:
                    db.session.add(CommunityMember(user_id=user.id, community_id=community.id, role="member"))
                if (user_index + index) % 4 == 0:
                    db.session.add(CommunityFollow(user_id=user.id, community_id=community.id))
        db.session.commit()

        print("Creating valuable posts, comments, replies, votes, and saves...")
        post_rows = [
            ("I studied for 8 hours today and somehow learned less than yesterday", "Does anyone else feel like there are days when you spend the entire day studying but nothing actually sticks?\n\nYesterday I studied for only 2 hours and understood everything. Today I spent almost 8 hours and feel completely lost.\n\nMaybe consistency matters more than study time.", "discussion", "nina", "studymethods", "Study", 2, ["alex", "zoe", "rhea", "emma"], [("zoe", "That sounds like saturation, not failure. Sleep and spacing usually beat one huge block.", ["Exactly. The brain needs recovery time to actually store things."]), ("rhea", "When I hit that wall, I switch to solving one tiny problem instead of rereading everything.", []), ("alex", "Two focused hours can beat eight anxious hours so easily.", [])]),
            ("What's one skill every college student should learn before graduating?", "Everyone talks about coding, AI, and communication.\n\nBut if you could only choose ONE skill that would help someone for the rest of their life, what would it be?\n\nMy vote goes to public speaking.", "question", "emma", "careeradvice", "Skills", 4, ["admin", "mira", "maya", "nina"], [("mira", "Asking good questions. It helps in class, interviews, friendships, and work.", []), ("maya", "Writing clearly. If you can explain your thinking, people trust your work faster.", []), ("devon", "Basic money management. Future-you will be grateful every month.", [])]),
            ("Our team submitted the project 3 minutes before the deadline", "The project wasn't even compiling 20 minutes before submission.\n\nOne person was fixing bugs.\n\nOne was writing documentation.\n\nOne was making the presentation.\n\nSomehow we submitted it 3 minutes before the portal closed.\n\nEngineering teamwork at its finest.", "discussion", "rhea", "computerscience", "Projects", 6, ["sam", "alex", "omar", "nina"], [("sam", "The final 30 minutes of a project contain more teamwork than the previous 30 days.", []), ("emma", "This is also a great story for interviews if you frame the lesson well.", []), ("alex", "The portal closing countdown creates superpowers.", [])]),
            ("I deleted Instagram for 30 days", "I expected productivity to increase dramatically.\n\nInstead, I realized I opened my phone every few minutes without even thinking.\n\nThe habit was stronger than the app itself.\n\nAnyone else tried a social media detox?", "discussion", "zoe", "mentalhealth", "Digital Habits", 8, ["rhea", "nina", "tariq", "alex"], [("tariq", "I replaced the app icon spot with a notes widget. The muscle memory was real.", []), ("nina", "Deleting the app helped, but grayscale mode helped more than I expected.", []), ("zoe", "The habit being stronger than the app is such an important observation.", [])]),
            ("Why do professors assume we understand everything instantly?", "Professor:\n\"Any doubts?\"\n\nClass:\nSilent.\n\nProfessor:\n\"Good, let's continue.\"\n\nMeanwhile everyone is confused.", "discussion", "alex", "memes", "Classroom", 10, ["mira", "rhea", "nina", "omar"], [("nina", "The silence is usually fear, not understanding.", []), ("rhea", "I started asking 'can you show one more example?' because it feels less scary than saying I am lost.", []), ("mira", "Office hours exist partly because this exact ritual fails everyone.", [])]),
            ("What's the best productivity tip you've ever received?", "Mine was:\n\n\"Don't focus on motivation. Focus on systems.\"\n\nChanged the way I work completely.\n\nWhat's yours?", "question", "alex", "askanything", "Productivity", 12, ["zoe", "emma", "devon", "nina"], [("emma", "Make the next action obvious before you stop working. Tomorrow starts faster.", []), ("devon", "Automate boring good decisions. Calendar, savings, reminders, templates.", []), ("zoe", "Design your environment for your tired self, not your ideal self.", [])]),
            ("I finally landed my first internship", "After applying to over 120 positions and getting rejected repeatedly, I finally got an offer.\n\nHonestly, the biggest lesson was not technical skills.\n\nIt was learning how to keep going after rejection.", "discussion", "emma", "careeradvice", "Internships", 14, ["admin", "rhea", "maya", "devon"], [("rhea", "Congratulations. The rejection stamina is real and nobody talks about it enough.", []), ("maya", "Please celebrate before immediately worrying about the next step.", []), ("admin", "This is the kind of persistence story that helps other students keep going.", [])]),
            ("AI is making students smarter and lazier at the same time", "We can learn faster than ever before.\n\nBut we can also avoid thinking for ourselves if we're not careful.\n\nHow do you personally use AI without becoming dependent on it?", "discussion", "rhea", "technology", "AI", 16, ["tariq", "nina", "sam", "emma"], [("nina", "I ask it to quiz me after I study, not explain before I try.", []), ("sam", "For code, I write the rough version first. Then I use AI like a reviewer.", []), ("tariq", "The question is whether it replaces thinking or exposes gaps in thinking.", [])]),
            ("Our college WiFi deserves an award", "Not for speed.\n\nFor surviving despite having 5,000 students connected simultaneously.\n\nThe fact that it works at all is impressive.", "discussion", "alex", "communitylife", "Campus", 18, ["sofia", "rhea", "omar", "noah"], [("rhea", "Submitting assignments on campus WiFi is an extreme sport.", []), ("sofia", "Somehow it fails only when attendance forms open.", []), ("omar", "It has character. Mostly buffering, but character.", [])]),
            ("What is your biggest regret from first year?", "If I could go back, I would spend less time worrying about grades and more time building skills and friendships.\n\nCurious what others would change.", "question", "mira", "askanything", "First Year", 20, ["emma", "nina", "zoe", "alex"], [("emma", "I would start small projects earlier. They teach confidence in a way lectures cannot.", []), ("zoe", "I would ask for help sooner instead of treating confusion like a personal flaw.", []), ("nina", "I would join one club properly instead of attending five orientations and disappearing.", [])]),
            ("Small habits that changed my life", "Three habits:\n\n- Walking every morning\n- Reading 10 pages daily\n- Planning tomorrow before sleeping\n\nNone of them are impressive individually.\n\nTogether they've completely changed my routine.", "discussion", "zoe", "fitness", "Habits", 22, ["nina", "alex", "priya", "devon"], [("nina", "Ten pages daily is underrated because it is too small to intimidate you.", []), ("devon", "Planning tomorrow before sleeping also reduces random spending for me.", []), ("alex", "Small habits are boring until they quietly become your personality.", [])]),
            ("Why do group projects always follow the same pattern?", "One person does everything.\n\nTwo people disappear.\n\nOne person suddenly becomes active one day before submission.\n\nIt's a universal law.", "discussion", "alex", "memes", "Group Projects", 24, ["rhea", "sam", "nina", "omar"], [("sam", "The disappearing people always return with 'what should I do now?' at 11 pm.", []), ("rhea", "Shared checklists help, but they do not solve human mystery.", []), ("nina", "Group projects reveal project management skills more than subject knowledge.", [])]),
            ("Built my first app this weekend", "It's ugly.\n\nIt's full of bugs.\n\nThe UI looks terrible.\n\nBut it works.\n\nAnd honestly that feels amazing.", "discussion", "sam", "computerscience", "Build Log", 26, ["rhea", "maya", "emma", "alex"], [("rhea", "Working beats perfect. Now you have something real to improve.", []), ("maya", "Ugly first versions are how good interfaces start. Keep screenshots of the progress.", []), ("emma", "That first shipped thing is portfolio gold if you write what you learned.", [])]),
            ("What are some underrated YouTube channels for learning?", "Everyone knows the big channels.\n\nI'm looking for hidden gems that teach valuable skills, whether it's business, design, coding, productivity, or communication.", "question", "nina", "studymethods", "Learning", 28, ["maya", "rhea", "emma", "tariq"], [("maya", "Look for channels where people critique real work, not just teach polished theory.", []), ("rhea", "Conference talks with low view counts are often better than tutorial playlists.", []), ("tariq", "University lecture channels can be dry, but the quality is often excellent.", [])]),
            ("The smartest student in my class doesn't study the most", "What surprised me is that they're not working 15 hours a day.\n\nThey simply understand concepts deeply and stay consistent.\n\nEfficiency beats intensity.", "discussion", "nina", "studymethods", "Consistency", 30, ["zoe", "rhea", "alex"], [("rhea", "Depth wins because shallow repetition feels productive without fixing the gap.", []), ("zoe", "Also, sustainable routines survive exam season better than panic marathons.", []), ("alex", "Efficiency beats intensity is going on my wall.", [])]),
            ("What's something you believed in first year that turned out completely wrong?", "I genuinely thought grades alone would determine career success.\n\nThe more seniors I meet, the more I realize skills, networking, and projects matter too.", "question", "emma", "careeradvice", "Career", 32, ["admin", "devon", "maya", "rhea"], [("maya", "I thought talent mattered more than feedback. Feedback changed everything.", []), ("devon", "I thought earning money would automatically mean managing money well. It does not.", []), ("rhea", "Projects made the theory feel real. Grades did not do that alone.", [])]),
            ("Late-night campus walks hit differently", "No assignments.\n\nNo deadlines.\n\nNo crowds.\n\nJust silence and cool air.\n\nSometimes those moments are the best part of college.", "discussion", "sofia", "communitylife", "Campus Life", 34, ["hana", "noah", "alex", "zoe"], [("hana", "The campus looks like a completely different place at night. Softer edges everywhere.", []), ("noah", "Late walks need their own playlist.", []), ("zoe", "Tiny peaceful moments count as recovery too.", [])]),
            ("If you had Rs 10,000 to invest in yourself, what would you buy?", "Courses?\n\nBooks?\n\nGym membership?\n\nSoftware?\n\nEquipment?\n\nCurious where people think the highest return comes from.", "question", "devon", "personalfinance", "Self Investment", 36, ["emma", "sam", "zoe", "nina"], [("emma", "A good microphone, one interview outfit, and a few targeted books would go far.", []), ("sam", "Equipment only if it removes friction from something you already do consistently.", []), ("zoe", "Health basics have a huge return. Shoes, gym, therapy session, checkup.", [])]),
            ("What are some signs that someone will be successful?", "Not rich.\n\nNot famous.\n\nJust successful.\n\nWhat habits or behaviors make you think, \"This person is going places\"?", "question", "mira", "askanything", "Growth", 38, ["emma", "nina", "devon", "alex"], [("emma", "They follow up. Most opportunities quietly belong to people who follow up well.", []), ("nina", "They can admit they do not understand something without making it dramatic.", []), ("devon", "They keep promises to themselves, especially small ones.", [])]),
            ("The best advice I received this year", "\"Your future is built by what you do repeatedly, not occasionally.\"\n\nSimple sentence.\n\nHuge impact.\n\nWhat's the best advice you've heard recently?", "discussion", "alex", "askanything", "Advice", 40, ["zoe", "emma", "nina", "mira"], [("zoe", "Rest before you are forced to rest. Still learning that one.", []), ("emma", "Make it easy for people to help you: be specific, prepared, and grateful.", []), ("mira", "Do the boring maintenance. Relationships, health, money, skills. All of it.", [])]),
        ]

        posts = []
        comments = []
        voter_names = list(users.keys())
        for index, (title, content, post_type, author, slug, flair, age_hours, voters, comment_rows) in enumerate(post_rows):
            post = Post(
                title=title,
                content=content,
                post_type=post_type,
                flair=flair,
                author_id=users[author].id,
                community_id=communities[slug].id,
                created_at=now - timedelta(hours=age_hours),
                updated_at=now - timedelta(hours=max(age_hours - 1, 0)),
                is_pinned=index in (1, 8),
            )
            db.session.add(post)
            db.session.flush()
            posts.append(post)

            for voter in voters + voter_names[: (index % 8) + 4]:
                if voter in users and users[voter].id != post.author_id:
                    if not PostVote.query.filter_by(user_id=users[voter].id, post_id=post.id).first():
                        db.session.add(PostVote(user_id=users[voter].id, post_id=post.id, vote_type=1))

            for comment_offset, (commenter, body, replies) in enumerate(comment_rows):
                comment = Comment(
                    content=body,
                    author_id=users[commenter].id,
                    post_id=post.id,
                    created_at=post.created_at + timedelta(minutes=18 + comment_offset * 21),
                )
                db.session.add(comment)
                db.session.flush()
                comments.append(comment)

                for voter in voter_names[: ((index + comment_offset) % 7) + 5]:
                    if users[voter].id != comment.author_id:
                        db.session.add(CommentVote(user_id=users[voter].id, comment_id=comment.id, vote_type=1))

                for reply_offset, reply_text in enumerate(replies):
                    reply_author = users[voter_names[(index + comment_offset + reply_offset + 3) % len(voter_names)]]
                    reply = Comment(
                        content=reply_text,
                        author_id=reply_author.id,
                        post_id=post.id,
                        parent_comment_id=comment.id,
                        created_at=comment.created_at + timedelta(minutes=9 + reply_offset * 8),
                    )
                    db.session.add(reply)
                    db.session.flush()
                    comments.append(reply)

        db.session.commit()

        print("Creating resources, saved posts, follows, notifications, and active chats...")
        resource_rows = [
            ("Resume Bullet Bank", "Examples of stronger resume bullets for projects, jobs, and volunteer roles.", "notes", "pdf", 94000, "careeradvice", "emma", 144),
            ("Algorithms Quiz Recovery Plan", "A one-week plan for repairing weak spots after a bad quiz.", "notes", "pdf", 78000, "computerscience", "rhea", 121),
            ("Monthly Budget Sheet", "Simple rent, food, transport, savings, and subscription tracker.", "templates", "xlsx", 52000, "personalfinance", "devon", 182),
            ("Roommate Agreement Template", "Plain-language checklist for rent, guests, chores, bills, and move-out expectations.", "other", "docx", 64000, "housing", "liam", 98),
            ("Meal Prep Sauce Matrix", "Mix-and-match sauces for bowls, wraps, noodles, and salads.", "notes", "pdf", 76000, "cooking", "priya", 156),
            ("Beginner Gym Confidence Plan", "Four weeks of low-pressure movement and gym familiarization.", "guides", "pdf", 98000, "fitness", "zoe", 113),
            ("Jaipur Lean Trip Map", "Budget route notes, food stops, and heat-break planning.", "notes", "pdf", 188000, "travel", "lee", 77),
            ("Dorm Desk Shelf Cut List", "Dimensions and assembly steps for a compact plywood desk shelf.", "projects", "pdf", 113000, "diy", "sam", 69),
            ("Photo Walk Prompt Sheet", "Creative prompts for light, texture, reflections, and portraits.", "projects", "pdf", 87000, "photography", "hana", 55),
            ("News Source Checklist", "Quick questions for checking sources, dates, claims, and missing context.", "notes", "pdf", 61000, "worldnews", "tariq", 91),
        ]

        for offset, (title, description, category, file_type, file_size, slug, uploader, downloads) in enumerate(resource_rows):
            db.session.add(Resource(
                title=title,
                description=description,
                file_path=f"demo-{slug}-{offset}.{file_type}",
                file_type=file_type,
                file_size=file_size,
                category=category,
                uploader_id=users[uploader].id,
                community_id=communities[slug].id,
                download_count=downloads,
                created_at=now - timedelta(days=offset + 1),
            ))

        for username, followed in [
            ("alex", "priya"),
            ("alex", "lee"),
            ("alex", "rhea"),
            ("rhea", "emma"),
            ("maya", "sam"),
            ("nina", "tariq"),
            ("omar", "noah"),
        ]:
            db.session.add(UserFollow(follower_id=users[username].id, followed_id=users[followed].id))

        for user_index, user in enumerate(users.values()):
            for post in posts[user_index % 5::6][:3]:
                if post.author_id != user.id:
                    db.session.add(SavedPost(user_id=user.id, post_id=post.id))

        for post in posts[:12]:
            db.session.add(Notification(
                user_id=post.author_id,
                notification_type="comment",
                title="New activity on your post",
                message=f"People are discussing: {post.title[:90]}",
                link=f"/posts/{post.id}",
                is_read=False,
                created_at=post.created_at + timedelta(hours=2),
            ))

        chat_lines = [
            "Welcome in. Drop quick questions here before making a full post.",
            "New members: check the pinned resources if you are looking for a starting point.",
            "Reminder: useful disagreement is welcome; personal attacks are not.",
            "Anyone joining the weekend thread later? I can help organize links.",
        ]
        for index, community in enumerate(communities.values()):
            room = ChatRoom(name=f"{community.name} Lounge", community_id=community.id)
            db.session.add(room)
            db.session.flush()
            members = community.members.limit(4).all()
            for line_index, line in enumerate(chat_lines):
                sender = members[line_index % len(members)].user if members else users["admin"]
                db.session.add(ChatMessage(
                    room_id=room.id,
                    sender_id=sender.id,
                    message=line,
                    timestamp=now - timedelta(hours=18 - line_index * 2 - index % 4),
                ))

        db.session.commit()

        print("\n" + "=" * 72)
        print("RICH REDDIT-STYLE DEMO DATA CREATED")
        print("=" * 72)
        print("Member:    alex / Alex123")
        print("User:      mira / Mira123")
        print("Admin:     admin / Admin123")
        print("Also try:  rhea / Rhea123, priya / Priya123, emma / Emma123")
        print("\nExplore: communities, voting, nested comments, saves, follows, resources, profiles, avatars, notifications, chats, and admin tools.")


if __name__ == "__main__":
    seed_demo_data()


