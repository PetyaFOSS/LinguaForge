define e = Character("Eileen", image="e")
default player = "Alex"
default gold = 3

define SHARED_ONE = _("Shared interface line.")
define SHARED_TWO = _("Shared interface line.")

image e = Solid("#333333")
image e happy = Solid("#336633")

label start:
    "The vault door hums in the dark."
    e "Good evening, [player]."
    e happy "You have {b}[gold]{/b} coins."
    e "Hello, {b}[player]{/b}!"
    e "She said, \"Wait for me.\""
    e "A backslash \\ and a line\nbreak."
    e "Percent: 100%% and braces {{literal}} and brackets [[note]]."
    e "First sentence."
    e "Second sentence."
    extend " And this is a continuation."
    menu:
        "Open the vault":
            e "The lock clicks."
        "Leave it closed":
            e "You step back."
    e "End of the sample."
    return
