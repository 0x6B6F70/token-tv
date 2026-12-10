# TokenTV

TokenTV draws AI usage limits as pictures on a computer and shows them on a GeekMagic desk clock that keeps its stock firmware.

## Language

### The clock's screen

**Clock**:
The GeekMagic SmallTV desk clock (SD_PRO or Ultra) running its stock firmware.

**Theme**:
One of the screens the clock's firmware draws, chosen on its settings page (Weather Clock Today, Photo Album, Time Style 1, ...).
_Avoid_: face (that is TokenTV's drawing), page

**Clock page**:
A theme other than the Photo Album, drawn by the clock itself, so its time stays right while the computer sleeps.
_Avoid_: home screen, time face

**Usage page**:
The Photo Album theme showing the one picture TokenTV uploaded.

**Rotation**:
The clock's own Auto Switch taking turns between a clock page and the usage page at a fixed interval, which TokenTV joins instead of holding the screen.
_Avoid_: slideshow (the album's autoplay between photos), carousel

**Face**:
One way of drawing usage into a 240×240 picture, such as Arcade.
_Avoid_: theme, skin

**Owner's photo**:
A picture in the clock's album that TokenTV did not write. TokenTV never deletes or changes one.
_Avoid_: user image

**Stale picture**:
A picture TokenTV wrote for a face that is no longer chosen, still in the clock's album. It must never be shown; on the Ultra, TokenTV removes it.

### Readings

**Model limit**:
A weekly limit that counts the use of one model only, such as Claude's Fable limit, beside the account's own weekly limit.
_Avoid_: scoped limit, extra window

**Used**:
The share of a limit's window already spent, as Claude's own usage panel shows it.

**Left**:
The share of a limit's window still available (100 − Used), as Arcade's battery shows it.
_Avoid_: remaining

### Logins

**Everyday login**:
The login a person's own CLI uses when no separate home is given. TokenTV reads it and, when asked to, renews it in place, never in a copy.
_Avoid_: default login, main login

**Separate login**:
A login kept in its own CLI home, apart from the everyday login, used only by the accounts that point there.
