# LoL-RandomElement-Sequence

[中文用户？点击此处查看中文介绍。](README.zh_CN.md)

This repository is mainly used to **count** random elements in special modes of League of Legends and form **human-readable** results.

## Features
1. Define a `LoLRandomElementSequence` class and standard methods of appending elements, recalling snapshots and clearing elements.
2. Support reading and exporting stat anvil sequence.
    1. Export stat anvil selection behavior <ins>sequence</ins> as timeline text or a json file.
    2. Copy stat anvil counter <ins>snapshot</ins> into clipboard, for pasting into **Adobe Premiere Pro** software subsequently.
    3. Export stat anvil counter <ins>sequence</ins> as a table.

## Environment Setup
1. Visit [Python official website](https://www.python.org) to download and install the latest Python release.
    - Refer to [Template: Python Installation and Global Environment Setup](https://zhuanlan.zhihu.com/p/2038292227298996375) for demonstration with pictures.
    - Before installation, please make sure "Add Python.exe to PATH" option is checked.
2. Input `pip install win32` in Command Prompt to install win32 library.

## Action Overview
```text
Sequence operation
├── 0: Exit the program
├── -2: Copy special symbols
│   ├── 0: Return to the last layer
│   ├── 1: Reroll symbol
│   ├── 2: Picked symbol
│   ├── 3: Transmutation symbol
│   └── 4: Mutation symbol
├── -1: Settings
│   ├── 0: Return to the last layer
│   ├── 1: Switch random element type
│   ├── 2: Export-copy strategy
│   ├── 3: Name identification strategy
│   ├── 4: Name export strategy
│   ├── 5: Tier export strategy
│   ├── 6: Input language
│   ├── 7: Output language
│   └── 8: Random element count strategy
├── 1: Add selections
│   ├── 0: Return to the last layer
│   ├── 1: Line by line
│   └── 2: From file
│       ├── 0: Return to the main menu
│       ├── 1: Timeline text
│       └── 2: Json
├── 2: Revert selections
├── 3: Export selections
│   ├── 0: Return to the last layer
│   ├── 1: Selection behavior sequence -> Timeline text
│   ├── 2: Selection behavior sequence -> Json file
│   ├── 3: Counter snapshot -> PR clipboard
│   └── 4: Counter sequence -> Table
├── 4: Reset selections
└── 5: Output current settings
```

## User Manual
The program provides very detailed hints to help users understand how to use its features. Some additional notes are listed below.
### 1/2/1: Timeline text
The timeline text of a selection screen may be composed of <ins>index</ins>, <ins>source</ins>, <ins>tier</ins>, <ins>reroll symbol</ins> and <ins>option text</ins>, corresponding to `Selection` type in [Random Element Sequence Program](英雄联盟随机元素序列.py).
- Index represents the position of the selection screen within a match.
    - Note: Only "supply" action increments index. "Reroll" and "select" action don't increment it.
- Source represents which event triggers the selection screen.
    - If a selection screen is automatically supplied by the default gameplay system with time going by, then source isn't marked. Such selection screens include the augment selection screens provided at fixed rounds in Arena and at fixed levels in ARAM: Mayhem.
    - Source must be exactly matched to a string in [League of Legends stringtable](https://explore.communitydragon.org/lol/pbe/game/en_us/data/menu/en_us/lol.stringtable.json).
- Selection screen tier represents the quality of a selection screen. It may be one of the fixed values: "<ins>Silver</ins>", "<ins>Gold</ins>" and "<ins>Prismatic</ins>".
    - The new tier, aka. "Sheenglow", introduced in Arena V5 is usually omitted. By design, Sheenglow means provided by Guest of Honor.
- Selection screen reroll symbol represents whether the selection screen is obtained by consuming a reroll of the selection screen **with the same index**. It's consistently displayed as "<ins>(↻)</ins>".
- Option text may be composed of <ins>tier</ins>, <ins>name</ins>, <ins>value</ins>, <ins>option reroll symbol</ins>, <ins>picked symbol</ins>, <ins>transmutation</ins> and <ins>mutation</ins>, corresponding to `Option` type in [Random Element Sequence Program](英雄联盟随机元素序列.py).
    - Options are concatenated by the separator <ins>comma</ins> ("<ins>,</ins>").
    - Refer to the selection screen tier for the fixed values of an option tier.
    - Value represents the value of an option. It's only seen in stat anvils.
    - Option reroll symbol represents whether an option is obtained by consuming a reroll of the option **with the same index of the selection screen**. Its fixed value is identical to the selection screen reroll symbol.
    - Picked symbol represents whether an option is selected. It's consistently displayed as "<ins>(√)</ins>".
    - Transmutation represents the random elements that an option transforms into - as a **one-time** event - upon being selected.
    - Mutation represents the **history** of all the random elements that an option has transformed into **over the course of the game** following its selection.
- A timeline text is **case-insensitive**.
- Transformation from a timeline text into selection behavior data has the following rules: (Here a selection screen reroll symbol and an option reroll symbol are collectively called <ins>reroll symbols</ins>.)
    - A timeline text with neither a reroll symbol nor a picked symbol produces a supply action.
    - A timeline text with a reroll symbol but without a picked symbol produces a reroll action.
    - A timeline text without a reroll symbol but with a picked symbol produces a supply action and a select action.
    - A timeline text with both a reroll symbol and a picked symbol produces a reroll action and a select action.

Next, I'll further illustrate how to write each part using several examples.
1. [Supply action and index, source and tier of a selection screen] "(4-1) (Stat Bonus) (Prismatic) Magic Penetration Shard, Heal & Shield Power Shard, Fortune Shard" ([10.0 Fortunate Cat! Level-1 Fortune Shard + Gamba Anvil! Wish Everybody Great Luck with Triple Fortune Shard!](https://youtu.be/FtJ0JI4NsHg?si=Tie6u0-nV1a5iosa&t=16203)):
    - "(4-1)" is the <ins>index text</ins>. "4" is the <ins>event index</ins>. "1" is the <ins>screen index</ins>.
        - Index is **not** required.
        - Index won't be saved into selection data. Once passed, it's lost.
            - Because this program requires all selection screens to be continuous.
        - To export timeline text, the index is automatically generated, starting from "1-1".
    - "(Stat Bonus)" is the <ins>source text</ins>. "Stat Bonus" is the <ins>source</ins>. It's an item.
    - "(Prismatic)" is the <ins>selection screen tier text</ins>. "Prismatic" is the <ins>selection screen tier</ins>.
        - Only the following two kinds of selection screens are allowed to not have a tier.
            - A selection screen provided by Guest of Honor. For example:
                - The fixed augment selection screen at Round 8 in Arena V5.
                - An augment selection screen provided by GoH Ambessa, Yone or Vayne.
            - An augment selection screen influenced by the effect of GoH Shaco's Absolute Chaos.
        - "Magic Penetration Shard, Heal & Shield Power Shard, Fortune Shard" is the <ins>option text</ins>.
        - Because this selection behavior has neither a reroll symbol nor a picked symbol, it produces a "<ins>supply</ins>" action.
2. [Reroll action V1] "(2-2) (Default) (Prismatic) (↻) Mystic Punch, Feel the Burn, Infernal Conduit" ([A Recall to the Antique URF Master Yi Thanks to CHERRY](https://youtu.be/wcU_wkSlVNA?si=JVoqmrHBLD98ND6Q&t=643)):
    - This selection screen is automatically granted by the system.
    - "(↻)" is the <ins>reroll symbol</ins>.
        - When the reroll symbol is put in front of options, it means the whole selection screen is rerolled.
    - Because this selection behavior has a selection screen reroll symbol but doesn't have a picked symbol, it produces a "<ins>reroll</ins>" action.
3. [Reroll action V2] "(1-2) (Default) (Prismatic) Heal & Shield Power Shard, Move Speed Shard (↻), Heal and Size Shard" ([不死斩剑圣 Stream Recording - 7 PM, 19/03/2026](https://www.bilibili.com/video/BV12yAVz6Eu4/?p=9&t=1383)):
    - "(↻)" is the reroll symbol.
        - When the reroll symbol follows an option, it means only an option is rerolled.
            - According to the type of the consumed reroll, this version can be further divided into two minor versions:
                - Global reroll. Applies to Arena V1 to V3.
                - Selection screen-independent reroll. Applies to Arena V4, Arena V5 and ARAM: Mayhem.
    - Because this selection behavior has a selection screen reroll symbol but doesn't have a picked symbol, it produces a reroll action.
    - You might notice that stat anvils can be rerolled. Actually, when stat anvil was initially introduced in Arena V3, reroll was enabled then. Check the following two examples:
        - [9 Augments + Full Prismatic! Can Yi Make A Way Out Despite Mortality? Witness Rags to Rings!](https://www.bilibili.com/video/BV1rfwCzUEXJ/?p=4&t=2342)
        - [An Antique Game: Guaranteed Fortune Shard + Double Shardholder + Full Items](https://youtu.be/06Ww6QfQweI?si=DHJipdcfyoPXLZPw&t=6324)
    - To tell you another secret: Fortune Shard may appear in both of the first two selection screens of prismatic stat anvils.
        - [不死斩剑圣 Stream Recording - 7 PM, 14/03/2026](https://www.bilibili.com/video/BV1jnwtz8EaG/?p=5&t=1271)
4. [Select action] "(7-1) (Prismatic Item) Repear's Toll (√), Cloak of the Starry Night, Shield of the Molten Stone" ([A Desperate Gambler Yi Achieves the Ultimate Turnaround!](https://youtu.be/dNqI2ECSO2I?si=ZNDtNVGup4oO3xJS&t=9548)):
    - "(Prismatic Item)" is the source text. "Prismatic Item" is the source. It's an item.
    - **Tier is always omitted for item anvils.**
    - "(√)" is the <ins>picked symbol</ins>.
    - Because this selection behavior doesn't have a reroll symbol but has a picked symbol, it produces a supply action and a "<ins>select</ins>" action.
5. [Reroll action V1 and select action] "(3-3) (Default) (Prismatic) (↻) Spirit Link, Summoner's Roulette, Accelerating Sorcery (√)" ([68 Shardholder! Accelerating Sorcery + Quest: Angel of Retribution! 500 Ability Haste + 4.57 Attack Speed! Time to Prove Anvil-Only Gwen!](https://youtu.be/kfecG3uQD1E?si=ieD3L7kcwoCZS_UX&t=1000)):
    - Because this seletion behavior has both a selection screen reroll symbol and a picked symbol, it produces a reroll action and a select action.
6. [Reroll action V2 and selection action] "(6-3) (Replace Augment) (Prismatic) Upgrade With Haste, Draw Your Sword, Tap Dancer (↻) (√)" ([2 Billion Stats of Jhin! The Only Surviving God in Arena! Infinite Stacking without Limits!](https://youtu.be/rvYaV1PD4qQ?si=rksZ-hA9hMjG6Pvl&t=20029))
    - Because this seletion behavior has both an option reroll symbol and a picked symbol, it produces a reroll action and a select action.
7. [Option name and value] "(11-1) (Stats on Stats on Stats!) (Silver) Swiftness Shard (11/10), Two Random Shards (1.7) (√) -> (Might Shard (1.7 × 1.5) + Lethality Shard (1.7 × 1.5)), Unbreakable Shard (11/10)" ([Steal Stats on Stats on Stats by Symbiotic Mutation! 2.7k damage of Aatrox! Destined One-Shot!](https://youtu.be/FDFwFKEuNf0?si=gBLqVVPxLVcTDkBV&t=10087)):
    - "(Stats on Stats on Stats!)" is the source text. "Stats on Stats on Stats!" is the source. It's an augment.
    - None of the three options have a unique tier. They use the selection screen tier.
    - "Swiftness Shard", "Two Random Shards" and "Unbreakable Shard" is the option's <ins>name</ins>.
    - "(1.1)", "(1.7)" and "(6.8/4.5)" are <ins>value text</ins> instances. The calculation results of "11/10", "1.7" and "11/10" are <ins>value</ins> instances.
        - The value text can be either a number or an expression.
            - Operators in an expression don't have to strictly follow the syntax of the programming language.
                - Braces ("{" and "}") and brackets ("[" and "]") are **forced** to take the place of parentheses.
                - Multiply sign ("×") is allowed to take the place of Asterisk ("*").
                - Divide sign ("÷") is allowed to take the place of Slash ("/").
        - Only <ins>stat anvils</ins> have values. The default value of a stat anvil is <ins>1</ins>, which can be omitted. The default value of other kind of random elements is 0.
        - The value of a common stat anvil equals <ins>the ratio of the current value to the minimum value</ins>. **Applies to Arena V3.**
            - This value doesn't represent the actual stat granted. To calculate the actual stat granted, users need to multiply the ratio with the corresponding base value, which may vary by game version.
        - The value of a Shardholder Value Shard is <ins>100 times of the bonus effectiveness</ins>.
        - The value of a Care Package is <ins>the amount of gold supplied</ins>.
8. [Option tier] "(5-2) (Default) Gold - Oathsworn, Gold - Vulnerability (↻) (√), Prismatic - Stuck in Here with Me" ([1k AD Katarina Tearing the Game with Slow and Steady and Vulnerability! 138 Shardholder! Absolute Stat of the New Arena!](https://youtu.be/04IR9eioFqM?si=fjnGgFzTjdNLWv0H&t=19289)):
    - This selection screen doesn't have a tier. Each option has its own <ins>option tier</ins>: "Gold - " and "Prismatic - " are <ins>option tier text</ins> instances. "Gold" and "Prismatic" are <ins>option tier</ins> instances.
9. [Transmutation] "(3-2) (Default) (Prismatic) Clown College, Transmute: Chaos (↻) (√) -> (Prismatic - Dual Wield + Gold - Lightning Strike), Back to Basics" ([Dual Wield + Lightning Strike from Transmute: Chaos! Blood of Wuju! 10AS Guaranteed!](https://youtu.be/i1bmdRqvA24?si=DnWq2-371MLmdWXv&t=6521)):
    - "Clown College", "Transmute: Chaos (√)" and "Back to Basics" are <ins>raw option text</ins> instances.
    - "-> (Prismatic - Dual Wield + Gold - Lightning Strike)" is the <ins>transmutation text</ins>.
        - Transmutation text is composed of <ins>individual option text</ins> and <ins>relation symbols</ins>.
            - All relation symbols are as follows:
                - Right arrow ("->") marks appearance of a new option level.
                - Left parenthesis ["("] marks the start of an option level.
                - Right parenthesis [")"] marks the end of an option level.
                - Plus sign ("+") works as the separator between options within the same transmutation level.
            - Individual option text has all features of an option text **except <ins>transmutation</ins> and <ins>mutation</ins>**. In this example, the individual option text is "Prismatic - Dual Wield" and "Gold - Lightning Strike".
        - If a transmuted individual option doesn't have a tier, then it uses its parent option's. This rule can be used iteratively.
10. [Multiple transmutation] "(4-1) (Default) (Silver) Fallen Aegis, Leg Day, Transmute: Gold (√) -> (Gold - Transmute: Prismatic -> (Prismatic - Transmute: Chaos -> (Prismatic - Mad Scientist + Silver - Tormentor)))" ([7.5k Damage of Prowler's Claw! The Primal One-Shotting Aatrox! A Single Silver Augment Makes It Double!](https://www.bilibili.com/video/BV1p7nSz2Ez8/?p=3&t=417)):
    - Transmutation can **nest**.
11. [Mutation] "(1-2) (Default) (Gold) Bread and Butter, Symbiotic Mutation (↻) (√) => Gold - Deathtouch (1) => Gold - Deathtouch (2) => Gold - Deathtouch (3) => Gold - Deathtouch (4) => Gold - Deathtouch (5) => Silver - Fire Sale (6) => Silver - Fire Sale (7) => Silver - Fire Sale (8) => Silver - Fire Sale (9) => Silver - Fire Sale (10) => Silver - Fire Sale (11) => Silver - Castle (12) => Silver - Fire Sale (13), Vegenance" ([150k Gold! 18k per Round! 42-Anvil Master Yi with Full Items! Fire Sale + Symbiotic Mutation!](https://youtu.be/HDDoZrzQ1T8?si=Qoif3R1cV71Rl1S5&t=360)):
    - Mutation text is composed of <ins>mutated option text</ins> and the <ins>mutation symbol</ins>.
    - "=>" is the <ins>mutation symbol</ins>.
    - Mutated option text has tier, name and <ins>mutation time</ins> information. In this example, mutated option text instances are "Gold - Deathtouch (1)", "Gold - Deathtouch (2)", "Gold - Deathtouch (3)", "Gold - Deathtouch (4)", "Gold - Deathtouch (5)", "Silver - Fire Sale (6)", "Silver - Fire Sale (7)", "Silver - Fire Sale (8)", "Silver - Fire Sale (9)", "Silver - Fire Sale (10)", "Silver - Fire Sale (11)", "Silver - Castle (12)" and "Silver - Fire Sale (13)".
        - Mutation time can be either a <ins>round number</ins> in Arena or the <ins>game time</ins> (after all, what if Symbiotic Mutation and Parasitic Mutation are introduced into ARAM: Mayhem?).

When the name identification strategy is set to "identify the element ids", users can use internal code to write <ins>selection screen source, tier and option name</ins>. Tier can be input in either integer or string form. For example:
- "(4-1) (Stat Bonus) (Prismatic) Magic Penetration Shard, Heal & Shield Power Shard, Fortune Shard" ⇔ "(4-1) (Items/6032) (2) MRP, HSP, Gold" (The integer form of "Prismatic" is 2)
- "(11-1) (Stats on Stats on Stats!) (Silver) Swiftness Shard (1.1), Two Random Shards (1.7) (√) -> (Might Shard (1.7 × 1.5) + Lethality Shard (1.7 × 1.5)), Unbreakable Shard (1.1)" ⇔ "(11-1) (Maps/Shipping/Map30/AugmentTags/StatsOnStatsOnStats) (Silver) Hybrid1 (1.1), Random (1.7) (√) -> (Hybrid2 (1.7 × 1.5) + LTH (1.7 × 1.5)), Hybrid3 (1.1)" (The string form of "Silver" is itself)

### 3/3: Counter snapshot -> PR clipboard
1. Following this example, enter stat anvil sequence data and save it into a text file or a json file.
    - Timeline text: [Stat Anvil Sequence - Malphite.txt](example/v2/StatAnvilSequence-Malphite-en_US.txt)
    - Selection data: [Stat Anvil Sequence - Malphite.json](example/v2/StatAnvilSequence-Malphite.json)
2. Before you select this option, make sure you've copied some text in a textbox of Adobe Premiere Pro application.
3. Set parameters like game mode, start index and resolution according to the hints.
4. Press Enter to copy the anvil counter one by one. Paste them into a PR textbox. Repeat this step until all counters are copied.
