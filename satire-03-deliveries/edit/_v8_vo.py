# -*- coding: utf-8 -*-
# Narration lines of V8 in narration order: (text, highlights, options).
# Same recording as v6/v7; line 2 of v6 is split so "רגע..." can be left out.
# Highlights: one accent colour, only on the word that carries the joke.
Y = "yellow"
LINES = [
    ("משלוחים לכל חלקי הארץ!", {}, dict(caption=False)),                     # 0  billboard
    ("מהירים, נוחים\\Nועד פתח הבית!", {}, dict(drop=True)),                  # 1  cut: "אשכול" inside 3 s
    ("רגע...", {}, dict(drop=True)),                                         # 2  cut: "אשכול" inside 3 s
    ("איפה אתם גרים?", {}, {}),                                              # 3
    ("אשכול?!", {"אשכול?!": Y}, dict(big=True)),                             # 4
    ("אה...", {}, {}),                                                       # 5
    ("אז אתם במסלול\\Nהמיוחד שלנו.", {}, {}),                                # 6
    ("מסלול פרימיום לתושבי הפריפריה.", {}, dict(caption=False)),              # 7  the card says it
    ("משלוח פעם בשבוע!", {"פעם": Y, "בשבוע!": Y}, {}),                        # 8
    ("באיזה יום?", {}, {}),                                                  # 9
    ("אנחנו לא אוהבים\\Nלהתחייב.", {"להתחייב.": Y}, {}),                      # 10
    ("משלוח עד הבית,", {}, dict(caption=False)),                             # 11 banner
    ("בתוספת תשלום על האומץ של הנהג.", {}, dict(caption=False)),             # 12 banner
    ("או נקודת איסוף.", {}, dict(drop=True)),                                # 13 the sign says it
    ("אתם עושים את המשלוח,\\Nאנחנו גובים עליו.", {"גובים": Y}, {}),          # 14
    ("ואם כל זה לא מתאים לכם,\\Nיש לנו פתרון נוסף.", {}, dict(drop=True)),  # 15
    ("אנחנו פשוט לא מגיעים.", {}, dict(drop=True)),                          # 16
    ("אבל אנחנו בישראל.", {"בישראל.": Y}, {}),                               # 17
    ("מבחינה גיאוגרפית, כן.", {}, {}),                                       # 18
    ("מבחינתנו,\\Nזה קצת יותר מורכב.", {"מורכב.": Y}, {}),                   # 19
    ("החבילה שלכם\\Nיצאה מסין,", {}, {}),                                    # 20
    ("חצתה אוקיינוסים\\Nוהגיעה לישראל!", {"לישראל!": Y}, {}),                # 21
    ("אבל מכאן לאשכול?", {}, dict(caption=False)),                           # 22 freeze + control room
    ("בואו לא נגזים.", {}, dict(caption=False)),                             # 23 control room
    ("משלוחים לכל חלקי הארץ!", {}, dict(caption=False)),                     # 24 end slate
    ("הפריפריה נמכרת בנפרד.", {}, dict(caption=False)),                      # 25 end slate
]
