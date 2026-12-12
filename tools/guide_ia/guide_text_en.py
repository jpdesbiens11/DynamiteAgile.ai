"""English text of the procedural guide « From a first Space to a complete Space with an AI agent » (tools/guide_ia/guide_pdf.py).

Same structure as guide_text_fr.py; the labels of the screens are those of the English interface (static/i18n/en_*.json).
"""

TEXT = {
    "lang": "en",
    "doc": "Procedural guide",
    "brand": "Co-Intelligence WorkFlow™",
    "page": "Page",
    "cover": {
        "kicker": "DynamiteAgile · Co-Intelligence WorkFlow™",
        "h1": "From a first Space to a complete Space",
        "hl": "with an AI agent",
        "sub": "The structure of a collaborative project, pass after pass: the agent proposes, the team decides.",
        "note": "Fictional example: the Rover, a self-driving learning robot",
        "meta": "Procedural guide · DynamiteAgile 0.60.145 · December 2026",
        "loop": ["Interview", "Get started", "AI package", "AI agent", "Preview", "Human review"],
    },
    "glance": {
        "title": "At a glance",
        "lead": "An empty Space does not become a project in a single prompt. It becomes one in **short passes**: at each pass, "
                "the AI agent reads the whole Space, completes **one family of artefacts**, and the team reviews what comes in "
                "before the next pass. The subject and the target standards change from one project to the next; the method does not.",
        "rules_title": "The six rules of the loop",
        "rules": [
            "**One pass, one family of artefacts**: requirements and tests, then the function tree, then the structure and the DFMEA…",
            "**The agent reads everything, returns little**: the .zip it receives holds the whole Space; its answer holds only what is new or changed.",
            "**Codes are the reference**: every item keeps its code; links are written `[[TST-FUN-04]]`; a new item takes a temporary "
            "code `+F1` until the import.",
            "**Nothing is overwritten**: a new item arrives ticked, a change arrives unticked, nothing is ever removed.",
            "**A backup before every import**, taken by the platform (⚙ Admin → Spaces → Backups).",
            "**The team decides**: everything arrives « To verify » or « AI draft »; « Accepted » and « Approved » stay human decisions.",
        ],
        "need_title": "What you need",
        "need": [
            "DynamiteAgile installed (an online server or the team's Windows PC) and an administrator account.",
            "An AI agent that reads a .zip and returns one: Claude, ChatGPT, Gemini, Copilot… Without files, it can return a JSON block.",
            "45 minutes for the interview of pass 0, then 15 to 30 minutes of review per pass.",
        ],
        "rover_title": "The Rover, pass by pass",
        "rover_head": ["Pass", "What the agent completed", "New", "Refused"],
        "rover": [
            ["0", "Space, team of 4, needs, Storyline, time codes", "—", "—"],
            ["1", "Requirements and Test Base, links to the tests", "44", "0"],
            ["2", "Function tree, inputs / outputs, parts", "71", "0"],
            ["3", "Functional structure, project risks, DFMEA", "113", "0"],
            ["4", "Dynamite wiki (one page in Word) and Agile backlog", "65", "0"],
            ["5", "Stabilisation: 164 identical, 3 refinements confirmed", "1", "0"],
        ],
        "rover_note": "Each pass also gave back the English of its texts: the FR | EN switch covers the whole Space.",
    },
    "passes": [
        {
            "n": 0, "title": "Interview and Get started",
            "goal": "The Space is born from an interview: the team answers, the agent writes the Project Starter file, DynamiteAgile "
                    "checks it, then creates the Space in one transaction.",
            "steps": [
                "On a new installation, the Dashboard offers **« Start here »**; otherwise: ⚙ Admin → Spaces → **Get started**.",
                "Click **Copy the English prompt** and paste it into a new conversation with your AI agent.",
                "Answer the questions, one at a time (about 27): the product in one sentence, the team, the study profiles, "
                "the number of weeks, the industry, the target standards. « I don't know » is always a choice.",
                "Save the .json file the agent gives and drop it at step 2: **nothing is created** before you confirm.",
                "Read the preview (what will be created, the team, the time codes, what blocks), then click **Create the Space**.",
                "Hand over the **temporary passwords**, shown once; each person chooses their own at first sign-in.",
            ],
            "shots": [("p0_prompt", "Get started: the interview prompt goes to the AI agent."),
                      ("p0_check", "The file comes back: the preview shows what will be created before anything is written.")],
            "box_title": "Users and Timesheet from pass 0",
            "box": [
                "Each team member named in the interview gets an account and a **role in the Space** (Space admin, editor, reader); "
                "none is a platform administrator.",
                "The Space gets its **time codes** (the PDP ones, A-01 … D-21, by default) and becomes the team's **default Space**: "
                "Dashboard, search and timesheet open on it.",
                "Later, one more person is added in ⚙ Admin → Users; the AI package never creates an account.",
            ],
            "check": ["The Space, the team and the needs are there.", "The standards named are « To verify »."],
        },
        {
            "n": 1, "title": "Requirements and tests",
            "goal": "From the needs to verifiable requirements, and from each requirement to the test that proves it.",
            "objective": "From the needs and the Storyline, write the product's verifiable requirements, then the Test Base: at least "
                         "one test per requirement, linked by its code (test_ref) and cited in the acceptance criteria with "
                         "[[TST-…]]. Name the target standards: they will stay « To verify ».",
            "steps": [
                "In the Space's left margin, open **AI package**. Leave everything ticked: the agent reads the whole Space.",
                "Choose the task **Complete**, the English option **« The AI gives the English of each text it writes »**, and paste "
                "the pass objective into **Goal**.",
                "Click **Download the package (.zip)** and give it to the agent with the message below. The .zip holds "
                "`LISEZ-MOI_IA.md`, its exact instructions, and `codes.json`, every code of the Space.",
                "Drop the .zip the agent returns into **2. Import the answer**. Each line is rehearsed by the checks of its screen: "
                "the preview says what is **new**, **changed**, **identical** or **refused**, with the reason.",
                "Click **Apply the selection**: a backup of the Space is taken, then everything is written at once.",
            ],
            "message": "Here is the AI package of the ROVER Space. First read LISEZ-MOI_IA.md, then do the objective written at the "
                       "top. Return a .zip of the same shape, with data/traductions_EN.json, then a short list of what you added "
                       "and why.",
            "shots": [("p1_pack", "AI package: what the agent reads, the task, the English and the goal."),
                      ("p1_preview", "Preview: new ticked, changed unticked, refused explained. Nothing is removed."),
                      ("p1_requirement", "[[CODE]] links tie the requirement to the tests that prove it…"),
                      ("p1_test", "… and the test shows the requirements that cite it.")],
            "check": ["0 refused; otherwise fix the package and import it again.",
                      "Every requirement has at least one test (Testing → Requirements verification)."],
        },
        {
            "n": 2, "title": "Function tree",
            "goal": "Diamond: what the product must do, from the primary function to the technical functions, and the parts that carry them.",
            "objective": "From the Storyline and the requirements, propose Diamond's function tree (primary, secondary, tertiary, "
                         "technical functions; how · why · when), the system inputs and outputs, and the parts with the functions "
                         "they carry. Temporary codes +F1, +IO1, +P1 to link what is new.",
            "steps": [
                "Export a new package: it now holds the requirements and tests of pass 1.",
                "Paste the objective of pass 2, give the .zip to the agent, import its answer.",
                "In an empty Diamond, the first function without a parent becomes the **primary function**.",
                "Review the tree: one function per verb + object, a single branch per function, functions outside the tree to attach.",
            ],
            "shots": [("p2_tree", "The function tree: primary, secondary, tertiary, technical.")],
            "check": ["Each tertiary function answers a « how? » of its secondary.",
                      "The parts sit on existing functions."],
        },
        {
            "n": 3, "title": "Structure, risks, DFMEA",
            "goal": "How the functions exchange, what can go wrong, and the test that detects each failure.",
            "objective": "Propose the functional structure (flows of energy, matter and information between the inputs / outputs and "
                         "the functions), the project risks (probability × impact, strategy, owner) and the AIAG-VDA DFMEA: each "
                         "failure mode linked to its key test (test column) and cited with [[TST-…]].",
            "steps": [
                "Export, paste the objective, give the .zip to the agent, import its answer.",
                "Functional structure: the method tips flag a function that exchanges no flow.",
                "DFMEA: each line points to its key test in the Test Base; S, O, D give the RPN and the Action Priority.",
            ],
            "shots": [("p3_structure", "Functional structure: flows of energy, matter and information."),
                      ("p3_dfmea", "DFMEA: each failure mode points to its key test.")],
            "check": ["The CC / SC classes proposed are confirmed or refused by a person.",
                      "No « Nothing to report » line without a justification."],
        },
        {
            "n": 4, "title": "Wiki and backlog",
            "goal": "The living documentation in Dynamite and the work to do in Agile, tied to the rest by their codes.",
            "objective": "Write the pages of the Dynamite wiki (design, Test Plan, reports; a Word document is accepted) with [[CODE]] "
                         "links to the tests, requirements and functions, and the Agile backlog by MVP (Epics and Stories).",
            "steps": [
                "Export, paste the objective, give the .zip to the agent, import its answer.",
                "The pages arrive with their tree (a sub-folder = sub-pages) and the « AI draft » notice.",
                "A Word or HTML document returned by the agent becomes a page, with its headings, lists, tables and images.",
            ],
            "shots": [("p4_page", "The Test Plan: every test cited is a link."),
                      ("p4_backlog", "Agile: the backlog by MVP.")],
            "check": ["Each « AI draft » page has a reviewer.", "Stories are estimated by the team, not by the agent."],
        },
        {
            "n": 5, "title": "Stabilisation",
            "goal": "The agent reviews the whole Space; we measure what still moves.",
            "objective": "Review the whole Space: fix inconsistencies, complete the missing links between requirements, tests, "
                         "functions, DFMEA and pages. Return only what changes.",
            "steps": [
                "Export with the task **Review and complete**: each change will arrive unticked.",
                "Import: the preview counts the **identical** items.",
                "Click **Also tick the changes** only after reading them, then **Apply the selection**.",
                "Open **Changes**: every change keeps its author and its source, AI or human.",
            ],
            "shots": [("p5_preview", "Almost everything is « Identical »: the structure holds."),
                      ("p5_changes", "Changes: where, who, what, and the AI source.")],
            "stable_title": "When is the structure stable?",
            "stable": [
                "Nothing refused.",
                "The new items fit on one hand; the changes are refinements, not turns.",
                "The preview shows mostly « Identical » (Rover: 164 identical, 1 new, 3 refinements).",
                "Otherwise: one more pass on the family that still moves.",
            ],
            "check": [],
        },
    ],
    "review": {
        "title": "The review stays human",
        "items": [
            ["« To verify »", "A standard named by the agent: a person confirms the edition in force and the clause."],
            ["« AI draft »", "A page written by the agent: a reviewer corrects it and removes the notice."],
            ["Accepted · Approved", "Refused while the standard is not confirmed; always a team decision."],
            ["Changes", "They arrive unticked: the agent overwrites nothing unless a person ticks."],
            ["Rollback", "One backup per import: ⚙ Admin → Spaces → Backups."],
            ["Traceability", "Changes: every write, its author (the 3 letters) and its AI or human source."],
        ],
        "en_title": "FR | EN",
        "en": "At each pass, the agent gives back the English of what it writes (`data/traductions_EN.json`). The FR | EN switch of "
              "the top bar then translates the interface **and** the content of the Space; technical terms stay in English.",
        "en_shot": ("p5_french", "The same Space in French: the switch goes both ways."),
        "reuse_title": "Reuse for the next project",
        "reuse": [
            "Get started → **Template: Start from ROVER**: the stabilised Space serves as the agent's example for the new product "
            "(same level of detail, same style).",
            "A team that targets other standards keeps the loop and changes the objective of each pass.",
        ],
        "trouble_title": "If something blocks",
        "trouble": [
            ["A refused line", "The preview says why (unknown code, value out of list…): fix the package or ask the agent, then import again."],
            ["A duplicate flagged", "The agent recreated an item without its code: it arrives unticked; remind it of the code rules."],
            ["An agent without files", "It returns a single ```json``` block: paste it into « … or paste the answer here »."],
            ["A truncated answer", "An import never removes anything: run the agent again on what is missing."],
        ],
    },
    "end": {"h1": "Co-Intelligence™", "sub": "AI proposes. The team decides.", "foot": "dynamiteagile.ca · free software · on your server"},
    "labels": {"objective": "Objective to paste in the AI package", "message": "Message to the agent, with the .zip", "check": "Before the next pass",
               "steps": "Step by step", "pass": "Pass"},
}
