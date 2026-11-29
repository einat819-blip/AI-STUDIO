# -*- coding: utf-8 -*-
# Narration lines of V11 (V9 lines; old 14 and 19 split in two, see scripts/make_words_v11.py)
# (was: Narration lines of V9 (same recording and same line order as V8; only the caption line breaks,
# page breaks (\P) and highlights changed). One accent colour, on the word that carries the joke.
Y = "yellow"
LINES = [
    ("משלוחים לכל חלקי הארץ!", {}, dict(caption=False)),                       # 0  billboard
    ("מהירים, נוחים\\Nועד פתח הבית!", {}, dict(drop=True)),                    # 1  not used: "אשכול" inside 3 s
    ("רגע...", {}, dict(drop=True)),                                           # 2  not used
    ("איפה אתם גרים?", {}, {}),                                                # 3
    ("אשכול?!", {"אשכול?!": Y}, dict(big=True)),                               # 4
    ("אה...", {}, {}),                                                         # 5
    ("אז אתם במסלול\\Pהמיוחד שלנו.", {"המיוחד": Y}, {}),                       # 6  (2nd page lands on the VIP card)
    ("מסלול פרימיום לתושבי הפריפריה.", {}, dict(caption=False)),                # 7  the card says it
    ("משלוח פעם\\Nבשבוע!", {"בשבוע!": Y}, {}),                                 # 8
    ("באיזה יום?", {}, {}),                                                    # 9
    ("אנחנו לא אוהבים\\Nלהתחייב.", {"להתחייב.": Y}, {}),                        # 10
    ("משלוח עד הבית,", {}, dict(caption=False)),                               # 11 banner
    ("בתוספת תשלום על האומץ של הנהג.", {}, dict(caption=False)),               # 12 banner (wiped in on the word)
    ("או נקודת איסוף.", {}, dict(drop=True)),                                  # 13 the sign says it
    ("אתם עושים\\Nאת המשלוח,", {}, {}),                                       # 14a
    ("אנחנו גובים\\Nעליו.", {"גובים": Y}, {}),                                 # 14b (after a held pause)
    ("ואם כל זה לא מתאים לכם,\\Nיש לנו פתרון נוסף.", {}, dict(drop=True)),     # 15
    ("אנחנו פשוט לא מגיעים.", {}, dict(drop=True)),                            # 16
    ("אבל אנחנו\\Nבישראל.", {"בישראל.": Y}, {}),                               # 17
    ("מבחינה גיאוגרפית,\\Nכן.", {}, {}),                                       # 18
    ("מבחינתנו,", {}, {}),                                                     # 19a
    ("זה קצת\\Nיותר מורכב.", {"מורכב.": Y}, {}),                               # 19b (after a held pause)
    ("החבילה שלכם\\Nיצאה מסין,", {}, {}),                                      # 20
    ("חצתה אוקיינוסים\\Nוהגיעה לישראל!", {"לישראל!": Y}, {}),                  # 21
    ("אבל מכאן לאשכול?", {}, dict(caption=False)),                             # 22 control room: the sign says it
    ("בואו לא נגזים.", {}, dict(caption=False)),                               # 23 control room
    ("משלוחים לכל חלקי הארץ!", {}, dict(caption=False)),                       # 24 end slate
    ("הפריפריה נמכרת בנפרד.", {}, dict(caption=False)),                        # 25 end slate
]
