# What each screen does

A paragraph per screen, saying what it does today and what it already says, so a change has
one place to check before it adds a second copy. Installing, the iPhone, backups and the rest
of what the owner does outside the screens are in the [README](../README.md). Why a screen is
the way it is, is in [DECISIONS.md](DECISIONS.md).

Keep this short and true: when a screen's behavior changes, change its paragraph in the same
pull request. It describes the app as it is, not as the assessment wants it; where the two
differ, the last line of a section says where the screen is headed.

- Getting around: [The four places](#the-four-places) · [First run and the ways in](#first-run-and-the-ways-in)
- **Today**: [Today](#today) · [Worn](#worn) · [Trips](#trips)
- **Closet**: [Closet](#closet) · [An item](#an-item) · [Review](#review)
- **Add**: [Add](#add) · [Several pieces in one photo](#several-pieces-in-one-photo)
- **Wardrobe**: [Wardrobe](#wardrobe) · [Wishlist](#wishlist) · [A wish](#a-wish) · [Add a link](#add-a-link) · [Would this work?](#would-this-work)
- **Settings**: [Settings](#settings) · [Advanced settings](#advanced-settings)
- [Things that work the same everywhere](#things-that-work-the-same-everywhere)

## The four places

On a phone the bar at the bottom has the four places and Add: Today, Closet, Add (the round
button in the middle), Wardrobe and Settings. On a computer the sidebar starts with the app's
name, Nines, beside its mark (the empty dinner jacket of the icon), then Add clothes, then
Today, Closet and Wardrobe, with Settings at the foot. Everything else is one level down in the place it belongs to, and that place stays lit there: Worn and Trips in
Today, the review and Archived in the closet, Would this work?, the wishlist and a wish in the
Wardrobe, Advanced in Settings. While anything waits to be checked, Closet carries a dot (on a phone) or
the number (on a computer).

The app opens on Today once the closet has enough clothes to dress from, and on the closet
before that. A back link ("‹ Today", "‹ Closet", "‹ Wardrobe", "‹ Wishlist") goes back to the
page you came from, where you left it; on a page opened straight from its address it opens the
page it names. Back and Forward bring a page back to where you had scrolled it. The addresses of
the places that were merged (`/missing`, `/missing/check`, `/missing/item/<id>`, `/insights`,
and `/worn`, `/would-work`, `/wishlist`) open the page that holds them now and take its
address. Routes are in `frontend/src/router.tsx`, the places and the moved addresses in
`frontend/src/places.ts`.

## First run and the ways in

There is no passphrase: the first launch opens straight on the empty closet, which offers to
add a first item or to look around the demo closet. Who may come in is decided by the way in
(README, "Who can open your closet"). While Nines opens, the mark, the empty dinner jacket of
the icon, shows over "Opening your closet…". If the computer cannot be reached, a screen says so ("Nines isn't answering") and keeps trying; on a phone that has been used before, the saved closet is
shown with an offline banner and nothing can be changed.

On the computer, Nines opens from its icon: its window, or the browser it opens, comes in
with the window's key and nothing else is asked. The address typed into a
browser, or an old bookmark to it, shows only a page titled "Open Nines from its icon" (any
other address that leads to Nines says "Nines is not at this address"). A page left open
from before an update that tries to save says "This page is from an older Nines. Reload the
page, then try again." At the Cloudflare address (README, "Use it without Tailscale, through
Cloudflare"), Cloudflare asks for its emailed code first; a visit that reaches Nines without
Cloudflare's sign-in shows "Sign in through Cloudflare first". Through Tailscale, a visit that
Tailscale does not say who is making shows "Nines could not tell who you are" (be signed in to
your Tailscale; if you are, check on the computer that Tailscale is set up there), and
Tailscale's public Funnel shows "Nines is not on the open internet". These come from the server
(`backend/closet/gate.py`), not the page. A page already open, or kept on the device for offline, that the
server then turns away shows "Nines didn't let this device in" with the server's sentence and
**Reload**. When Cloudflare's sign-in runs out while the page is
open there, the page loads itself again in full so Cloudflare can ask for a new code, at most
once every two minutes (`frontend/src/signin.ts`); on the computer and through Tailscale,
losing the connection shows the offline banner as before.

## Today

`/today`. The day's weather for the place saved in Settings, an occasion and a mood to
choose, and outfits to swipe through (or reach by the dots under their heading, "Best for today"
or "Another idea", which say which one is in front), each drawn as worn (or laid out as pieces,
four to a row on a phone) with "I'm wearing this" under it, then, for an outfit Claude chose,
"Chosen by Claude" and its reading of the day, a warning in a coloured box when there is something
to watch for, and the reasons under "Why this works". On the smallest iPhone the first screen holds
an outfit of five pieces and its button. With too few clothes to dress you, Today says in one
headline what is still to add ("Add something for your legs and a pair of shoes, and Today can
dress you") with **Add clothes**, and offers no other day. As worn, a jacket or coat that opens is drawn open, and what you wear
under it that buttons or zips (a cardigan, a zip hoodie, a knit vest, a blazer) is drawn
fastened, its front showing between the coat's; a shirt worn open over a tee stays open inside
the coat's fronts. Each outfit is put on once it is in sight, the trousers, the shoes and the innermost top first,
then each layer coming down over the last; with less motion set on the device it is there at once. The rules choose outfits at once; when Claude may choose,
the outfits on the page stay there, dimmed, under a card saying Claude is choosing, until its
outfits replace them ("Show Nines' own picks meanwhile" lets you use the rules' outfits). "I'm
wearing this" records the outfit and its wears, and ends building around a piece: the card you tapped
stays where it is and says "You're wearing this today", with Undo where the button was, and the other
outfits stay behind the dots with "Wear this instead"; nothing is put in above them. Coming back later
that day, the outfit you wear is on the first card. When Nines on your
computer can't be reached, "I'm wearing this" still works: the outfit shows as worn at once, is kept on
this phone for the day you tapped, and is sent when Nines answers (the offline banner says so); Undo
before then simply forgets it. Wearing another outfit instead of one Nines already has waits until it
can be reached. A piece's ⋯
opens a sheet with "Not this piece", which swaps it out, and "Build around this piece"; both
are kept for the rest of the day and said under the outfits, beside "Changing an outfit" (which
says how, folded), as "Built around …" and "Without …", each with its × to undo it, and **Clear
all** for two or more; the outfit and its button do not move. Now and then the last outfit is an outing: built around a piece you love or like and have not
worn in four weeks or so, with one sentence under its button saying so ("An outing for your tweed jacket:
you love it and have not worn it since 2 Oct."); at most once every five days, never on a day ahead, a trip
or when you build around a piece yourself, and "Not this piece" on it gives an ordinary outfit back for the
day. When the weather cannot be fetched, one line says "No forecast." with Try again (not while
offline). Change, beside the weather, opens a sheet, Where you are, with today's
temperatures and "Somewhere else, or out all day?" folded under them: a note about the day
("In Lisbon until Friday") changes what is dressed for. Under the outfits you can write to
Claude about them; it answers, may change the outfits, and may offer something to remember,
which is kept only when you tap it, with Undo beside it once kept. When Today's outfits (or its
plans with them) can't be read, one message says so in the words every screen uses, with one **Try
again** that asks again for all of it, and the weather line says "The weather isn't known yet."
Offline, the outfits saved on this phone earlier today show, with when in a few words where Change
is ("saved at 08:12"); the offline banner says the rest, once.

**Another day**, beside the heading, opens a sheet with tomorrow and the next days by name (a day
you planned says Planned, a day of a saved trip names the trip) and a date of your choice, up to
60 days ahead. A day opens at `/today/day/<date>` in Today's own layout: its name as the heading
(on a phone one row, "‹ Wed 25 Nov" with Another day, the arrow going back to Today), its weather
(the forecast where it reaches, else "usually, on these dates", or a mild day with one short line,
"No forecast for that day.", and Try again when the weather service could not be reached), one line
of fixed height about the plan ("Nothing planned yet.", or **See other outfits** when the outfit shown
is the plan), and outfits by Nines' own rules under "Best for Sat" (the planned outfit under "Your plan for Sat"),
with **Wear this on Saturday**. On the
smallest phone an outfit of five pieces and its button are on the first screen. That keeps the
outfit for the day: a plan, not a wear (nothing worn, nothing in the laundry). The planned outfit
says "Planned" with **Remove the plan** beside it, at once (the day opens on its plan); taking a plan
away, or replacing it, leaves Undo in the line. A piece away is offered for a day ahead only when you
expect it back before that day, and any outfit that counts on one says so under its button ("This
counts on your navy blazer being back by then."). When your plans can't be read, the line says so
with Try again, as every screen does; when the day's outfits can't be read, one message names the day
("Couldn't load the outfits for tomorrow.") with one Try again. A day more than 60 days ahead (an
address kept from before) says "Nines dresses days up to 60 days ahead." with **Back to Today**, and
the sheet says the same under its date box when the date typed is too far.
Change on that day opens a word about the day ("Dinner at eight"), read by Claude like today's note,
with the same sentence saying what is sent. A day inside a saved trip says the trip has its outfit,
with **See the trip**, and has no occasion or mood to choose. Offline, a plan made earlier shows from what
the device kept, laid out as online, with Remove the plan off until Nines can be reached. On the
morning of a planned day Today opens on the plan with one line saying so (and the word about the
day) and offers **See other outfits**; a piece swapped because it cannot be worn by then is named under
the outfit's button, where it moves nothing (a piece away with where it is: "Your navy blazer is at the
cleaner's until Friday 27 November, so another piece takes its place."). On
the days before, a planned piece that wearing would leave in the wash on its day is not offered; its
choices say why if it is in an outfit anyway, with **Build around it anyway**. When holding it back would
leave no outfit at all, Today offers the outfit anyway and says once, under its button, "This outfit uses your
white tee, which you planned for Saturday." The plans of the
coming week are one line on Today ("Saturday and Monday are planned."), each day a link (with one day,
the whole line). **Keep this
outfit**, under each outfit's button, keeps it under Worn without wearing it.

**A trip covers today.** On a day inside a trip saved in Trips, Today dresses for where the trip is
without a note: the weather is the trip's place's (the weather the trip has for today when it cannot be
looked up), the trip's own outfit for the day comes first (under its button, "Your trip planned this outfit
for today."), and the other outfits come only from what you packed, each piece no more often than the trip
allows before a wash; a piece's choices say "Another piece comes from what you packed." One line of fixed
height over the outfits says "Day 3 of 7 of your trip to Lisbon." and opens the trip. Today opens on the trip's occasion
for the day in one ask (a chip you tap is your own choice). Claude does not choose on such a day; Nines' rules do. Behind Change,
first, **Not on this trip today** dresses you from your whole closet at home for the rest of the day (on every
device, and after a reload); the line then says "You're not on your trip today." with Undo. A note that puts
you somewhere else, or an outfit you planned for today, wins over the trip; building around a piece or wearing
an outfit again stays on the trip (a piece you build around is offered even if it stayed at home). When two
trips hold today, the one that started later is the one you are on. Offline, Today shows what this device kept,
line included. In that sheet on a trip day, the place saved is labelled "At home", and its search "Change where home
is": it changes home, not the trip. From a piece's page, **Build an outfit around it** on a trip day builds from the
bag; a packed piece counts as clean and with you, whatever the laundry or the cleaner's at home says, and its
page says so. When nothing you packed makes an outfit, Today says so and points to Not on this trip today; a trip
that packed nothing dresses you from your whole closet, and when even that has no outfit Today gives the reason
(everything in the laundry, say). What you wear on the trip goes in your suitcase, and nobody is home to do the
laundry: a laundry day that falls on a day of a saved trip washes nothing, neither what is in the suitcase nor
what you left in the laundry at home. Both stay in the laundry until the first laundry day after the trip. If you
did the laundry on another day, **All clean** in the closet's laundry view says so.

**The day before a trip.** What you ticked as packed for a trip that starts tomorrow is in your suitcase, so
Today leaves it out of the outfits and says so once, in one line over them: "Packed for Lisbon, so left out
today.", which opens the trip (the trip's row further down is not shown then). Building an outfit around a
packed piece still works: it is your choice, and the rest of the outfit comes from what is not packed. To have
a piece back today, untick it in the trip.

Below that, when a trip starts within two weeks (or is under way, and is not today's), a row with its place,
when it starts and how much is packed ("Lisbon, in 12 days · 4 of 15 packed") opens it. Then Recent outfits: in the evening, or the next day, it asks first how the
outfit went, with every piece of it under the question; then the last outfits you wore (three
on a phone, a week's worth on a computer), each with its pieces and how it went, rated in place,
saying "Saving…" and "Saved" as it saves; the reasons offered follow the rating. Offline, a rating is
kept on this phone and sent when Nines answers, as "I'm wearing this" is. "See all" opens
Worn. When no trip is coming within two weeks and none is under way, the page ends with a line leading to
Trips. Tapping a
piece opens it (`/today/item/<id>`), and **Build an outfit around it** there comes back to Today built around it.

Temperatures can be typed when the forecast cannot be fetched. The demo closet's outfits are
the rules' alone; nothing about it is sent to Claude. A piece away (at the cleaner's, at the tailor's, lent out) is
not offered, and building around it says where it is ("at the cleaner's until Friday 27 November").
Swim trunks (and what you wear at home)
are never in the day's outfits, by the rules or by Claude, unless you build an outfit around
them or wear again an outfit they were in; a trip packs them for swimming. Shoes made for one sport (tennis shoes, golf shoes and
studded boots) are left out in the same way, even on an athletic day; when nothing made for
sport is clean, an athletic day's outfit says which pieces are a makeshift.

## Worn

`/today/worn`, from "See all" under Recent outfits; "‹ Today" goes back. A switch at the top
chooses between **What you wore** and **Outfits you keep** (`/today/worn/kept`). The outfits you
wore, newest first, each with its pieces, how it went (a rating and a note), and, behind ⋯ in
a sheet, "Wear this again" (Today keeps the pieces you can wear today, and fills the place of one
in the wash or waiting to be mended), "Keep this outfit", a way to put its pieces in the laundry,
and Remove. The outfits you keep are newest first, each with a name you can type in place (saved as
you leave the box), when it was kept, its pieces, a line when a piece has left the closet, and
**Wear this** (Today starts from it as from "Wear this again", and names a piece away with where it
is); behind ⋯, **Wear this on another
day** (the days sheet, then that day starting from it) and Remove, which leaves a line with Undo
(the count under the heading leaves it out until Undo).
With none kept, one sentence says how; when they can't be read, the page says so with Try again. Keeping the same pieces again says so instead. A piece
opens at `/today/worn/item/<id>`, and "‹ Worn" goes back to where you were. "Record an outfit"
opens a sheet with the day (today or an earlier day), a search, and your pieces in four groups
(tops, bottoms, shoes and extras), the ones worn most recently first; a tie, a watch or anything
else of category Other is among the extras and goes with the outfit's accessories. Choose two or
more and record them; a piece away that you record for today is back in your closet, and the
message says so. A day your phone calls today is taken even when the computer at home is a
time zone behind. An outfit for a day the pieces have been washed since (before the last laundry
day, or before you marked them clean) goes in the log but does not put them in the laundry again.
Offline, how an outfit went can still be given or changed: it is kept on this phone and sent when
Nines answers; recording, removing and the choices behind ⋯ wait until it can be reached.

## Trips

`/trips`, `/trips/new`, `/trips/<id>`, from the link at the foot of Today or its trip row;
"‹ Today" goes back from the list. Plan a trip: where, the first and last day, the
occasion, laundry on the trip, **Swimming or the beach**, and **Playing on the trip** (Tennis, Golf).
What is sent to look up the weather is folded under the search ("What is sent to look up the
weather"). Nines shows the weather for the
dates (the forecast where it reaches, otherwise what those dates are usually like), what to
pack with how many days each piece is worn ("What to pack · 9 pieces and 3 basics", counted as the
packing bar counts), basics, an outfit for each day, and "Why these counts" (closed until you open
it). When no day's weather can be looked up, a new trip says so in one sentence with **Try again**
and **Type the temperatures** (a low, a high and rain for each day, in a sheet), and shows no
packing list and no Save until a day can be dressed; the temperatures you type are kept with the
trip as "Your temperatures". "Not this one" swaps a piece and "I want to take this" insists on one. Swimming or
the beach turns on by itself when a day of the trip reaches 27°C; you can turn it on or off,
and your choice is kept when the trip is planned again, until you tap "Follow the forecast
again". While it is on, your swim trunks are
packed under **For swimming**, one pair for a trip of up to a week and two for a longer one,
never worn in a day's outfit; with none in your closet the trip says so there. Choosing Tennis
or Golf packs one pair of your tennis or golf shoes with the shoes, worn on no day; with none
that can go, the trip says so. Shoes for a sport and what you wear at home (lounge pants, a robe)
are otherwise packed only when you choose "I want to take this", beside the days, and are worn
on no day. A piece away is packed only when you expect it back before the first day, and the trip
then says it counts on it being back. What to pack comes first, under the weather: the days with something to watch for are
one line that opens, and a forecast that could not be had is said once. A packed piece's ⋯ opens
a sheet with "Not this one" and "See it". Each day's outfit shows up to five pieces in a row; on a
phone the pictures alone (a tap opens a sheet that names the piece, with "See it"), with the names
whole under them where there is room. A day's temperature is in the strip at the top, not again in
Day by day. The list of trips and the trip say the days with a warning the same way ("1 day has
something to watch for"). A
saved trip is a packing list to tick off, on the computer or the phone, with its choices under
"Change the trip". What you have ticked stays on the list when the trip is planned again, and can
be worn whatever the laundry at home says. Offline you can still tick what you pack ("You can still tick what you pack.", under the banner that
says Nines can't be reached): the ticks are kept on this phone and sent when Nines answers, and the
trip's choices wait. Once the trip has begun, the days already gone keep
their outfits and their weather, the days to come are dressed only from what you packed, and the
trip says the forecast changed only when it changed for the days still to come. A day on which you recorded
another outfit than the plan's counts what you wore, once the trip is planned again. Today's day is marked
**Today**, and Today itself dresses from the trip on that day (see Today). On the day before the trip, what you
have ticked is left out of Today's outfits; untick a piece to have it back.

## Closet

`/` (and `/archived`). A grid of your clothes with search (it finds a piece by its name, what it is,
its colour or shade, brand, material or a word of your notes; every word typed has to match) and,
beside it, one Filter button (what it is, laundry and away, and In use or Archived); the filters
that are on show under them as chips that remove themselves. The Filter sheet is titled "Show and
filter". **What it is**
lists the groups your pieces are in, and the one you choose opens to what is in it (Jeans, Trousers,
Shorts, then the kinds). At the top of the Filter sheet, **Show** chooses **Photos** or **Drawings**
for the grid: it starts from Settings' **Show drawings instead of photos** each time Nines is opened,
and changing it shows the other kind in the grid only, until then. Beside it, **Larger** or
**Smaller** pictures: two or three across on a phone (more to a row on a computer), remembered on
this device; a small tile shows the picture and the name on two short lines, cut after a whole word.
The search and the filters are kept in the closet's address: a reload, coming back from a piece or
from another place finds them, and your place in the list, as you left them. One line over the grid says what wants seeing to: "5 to
check · 4 in the laundry · 2 away" (to check: the pieces added and not checked yet, and those with a
detail Claude was unsure of; a part with nothing in it is left out, never "0 to check"). Each part
shows only those pieces, clearing the search and the kind chosen for that tap, as a chip that removes
itself: "Needs a check" then offers "Check them one at a time" (the review), and "In the
laundry" offers "All clean", each in a line under the search. After "All clean" that line says how
many you marked clean, with **Undo**, which puts each piece back in the laundry as it was; the
grid then says "Your laundry is empty.", and the line with **Undo** stays until you leave the view.
The closet does not open on a laundry view or a "Needs a check" view with nothing in it: it opens
on all your clothes, keeping your search and other filters ("Needs a check" waits for its count to
arrive before deciding). When pieces are away (at the cleaner's, at the tailor's, lent out), the
line says how many ("2 away"; the line wraps as text does). It shows those pieces as a
list, soonest back first, each saying where it is and when it is expected ("Expected back on Friday
20 Nov" once the day has gone by), with **It's back** beside it; a long name takes two lines, and a
tap anywhere on a row opens the piece. A piece brought back changes in its own row, which keeps its
place and height, to "Back in your closet" with Undo until you leave the view; the list is put in
order again the next time you open it. When nothing is away any more, the closet opens on all your clothes
rather than on an empty Away view, keeping your search and other filters. A piece in the laundry while it is away is counted as away, not
in the laundry. A tile shows the piece's picture and name, and, while
Nines is working on it, a small round mark with the step it is at (1 cutting out, 2
describing and drawing, 3 finishing the drawing): turning while it is being done, dashed while
it waits, a warning sign when a step failed. A piece away has a small round mark in the other
corner. While anything is being worked on, one line,
"Working on 3 items", floats above the grid and the tab bar; tapping it lists those pieces,
each with what is happening to it, and says once why they wait when it is something you can
see to in Settings. On a computer, choosing a piece opens it in a panel beside the grid; the grid keeps
as many pieces to a row and the piece stays where it was (the narrower Larger tiles then show a name
on two lines, cut only after a whole word), and **Close**, Escape or Back closes the panel. On a phone it opens as its own page.

## An item

`/item/<id>`. It reads in the order you go through a new piece. First the picture (photo, cutout
or drawing, and for some pieces the back), with a small mark on the drawing that lists what it
leaves out, and the name, which you type over in place. Straight under the name: **What is it?**
(the kind, with who said it, a sheet of kinds on a phone; for a shoe, the kind of shoe set in
Fix the details counts too; until a kind is chosen, what its category says, the same word as the
line under About it), the brand and the price, each saved as you leave it. Every change on the page
says "Saving…" and then "Saved" for a moment beside the box or row it changed, or "Didn't save" with
why in a message at the top; archiving is said in a message too. Changing any of these counts as having checked the piece, so it leaves the review.

Then "Wearing and washing": Wore it today, put in the laundry or mark clean, where the piece is,
**Build an outfit around it**, and when you wore it. Where it is is one sentence ("In your closet", "At the cleaner's until Friday 27
Nov", "Lent out since 3 Nov") with your note under it; **Change** opens a sheet with In your closet,
At the cleaner's, At the tailor's and Lent out, the day you expect it back and a short note (it stays
on your computer and is never sent to Claude). While it is away the row's button is **It's back**:
back from the cleaner's it is marked clean, back from the tailor's it is no longer marked as needing
mending, and back from being lent nothing else changes. The row then says what coming back did, with
Undo, for the rest of the day. While a piece is away, where it is leads the card and the laundry's
line and button ("Clean", **Put in the laundry**) are not shown; **Wore it today** stays. A piece marked as needing mending reads "In your closet, waiting to be
mended", with **Take it to the tailor's**. Wearing an away piece today (Wore it today, or an outfit
recorded for today) brings it back, and undoing that wear the same day sends it away again (removed on a later
day, the piece stays where it is). Undoing a return keeps the wears since in its count. The History fold says
when it went and came back.
**Build an outfit around it** opens Today built around the piece, as Today's own "Build around this
piece" does: in place of any piece built around before, with the pieces you left out still left out.
Back returns to the piece. In the laundry, away or not yet described, one line says when Today can
("Once it's clean, Today can build an outfit around it."); on a day a trip covers, a piece you packed counts as
clean and has the button. An archived piece, or one no outfit has a
place for (a tie, a watch), has neither. **When you wore it** lists the piece's wears, newest first:
a wear on a day you recorded an outfit with it shows that outfit's pieces as small pictures, the
day, and how it went; the same outfit worn on several days is one row ("3 times, last on 12
Nov"); a wear with no outfit is a plain dated line. Three rows are on the page; "All 5 outfits" opens
the rest in a sheet. A tap anywhere on a row, or on its ⋯, opens its choices: **Wear this again** (Today starts from that outfit, as from
Worn), then the days you wore it, newest first, each with a quiet Remove.
About it holds how you feel about it and one box, Notes for you and Claude, which Claude reads
when it chooses your outfits; it shows every note kept about the piece, and once you change it
the whole text is kept there.

Then how it looks. One line says what the piece is, its colour and how it sits ("Polo · Navy ·
Regular fit · Short sleeves"). It is read from the same description the drawing is made from,
with your corrections over it, so it never says something the drawing does not show; each word
of how it sits opens its detail to fix. "Something wrong? Tell Claude" opens Fix the details: a
sheet over the page (on a computer, a box under the button) with the drawing and a box, "What's
wrong with it?". Claude reads your sentence, says what it understood, and nothing changes until
you choose Make these changes. "Change the details one by one" shows every detail the drawing is
made from, by group, marked when you set it, with when Claude described the piece (a pair of
trousers' cuffs, turned up, rolled or ribbed, are under Hem and cuffs). Under the box, "Add to
the drawing" takes one line for what no detail shows (a patch, a panel, a tab, a line of
stitching): Claude draws it onto the drawing as it is, keeping the rest, and checks it against
the photo, in a minute or two, while you can close the sheet; the picture's strip says it is
being done. What Claude added shows on the closet picture and on the outfit figure, moving with
the garment. The sheet then lists what was added, how long it took and what it cost, with "Go
back to the drawing before" (and then "Go to the newer drawing") and "Take Claude's additions
off"; it says so when a detail changed the shape under them since. When Claude can't turn a
sentence in the box into a detail, "Have Claude draw it onto the drawing instead" moves it to
the line for you to send. Shoes don't have it: their drawing by Claude has its own note. In the
demo closet, or when Claude could not be reached, the button says "Something wrong? Change the
details" and the sheet opens on the details one by one, saying why.

Folds follow, closed until opened: Details (colour, pattern, where it lives, formality, season,
each a row that opens its choices, a sheet on a phone), Size, material and more (size, material,
date acquired, condition), then a shoe's photos, then History (every change, each of which can
be undone), and the last one, with Describe it again, Archive and Delete. A new photo can be
taken in place of the old one, and a cutout that failed can be tried again. Formality can be
one level or two next to each other, for a piece that could be either: under the levels, "It
can also be" offers the level below and the level above the one chosen, and the row then reads
"Smart casual to business". Choosing a level makes it one level again. Claude may give two
levels when it describes a photo; a formality you chose is never changed by describing it again.

The colour's choices end with the shades of the piece's colour, each with its swatch ("Shades of
green": Sage, Mint, Forest green, Hunter green, Teal). Choosing a colour keeps the choices open on its
shades and saves the colour alone: no shade is lit and the piece is drawn in the colour's own tone
until you choose one. Choosing a shade saves it with its colour and draws the piece in it. A shade you choose
stays yours when Claude describes the piece again, and choosing another colour puts it aside. It
is chosen only there: Fix the details does not list it.

A shoe also shows its photos sorted into views, near the end of the page. Once they are sorted,
the photo of the outer side is its photo in the closet, so the photo and the side drawing show
the same side (the inner side when no photo shows the outer one). When Claude could not tell the
outside from the inside, the photos ask which one shows the outside; at any other time, "Change
which photo shows the outside" under them puts right a swap Claude was sure of. Under "How it
looks", "Drawn by Claude from its photos" holds
the two drawings Claude makes from them: the shoe from the side, which is its picture in the
closet when it shows drawings, with a line on what makes it itself, and the drawing for the figure. Both are made
together, in several minutes. Either can be corrected with a one-line note: once there is a
side drawing, you choose whether the note is about the front or the side (the front unless you
choose), Claude changes only that drawing, and the line on what changed sits under it. Go back
to the drawing before undoes either kind of change. Until Claude's side drawing exists, or when
it cannot be made, the picture is traced from the side photo, with its own fixes in Fix the
details; once it exists, Fix the details offers only the plain drawing, and says how to correct
the side instead. Two shoes are drawn at the same time; a third waits for one of them. A shoe
drawn before gets its side drawn by itself, in the background.

While Nines is working on a piece, one strip over the bottom of its picture says how far it
has got: three dots for the three steps (cutting out, on the computer; describing and drawing,
by Claude, after which the drawing appears at once; and, for patterned clothes and shoes,
finishing the drawing: measuring the pattern, or sorting a shoe's photos, tracing it and
Claude drawing it), what is happening now, and where it runs and how long it takes, or what it
waits for (with Open Settings when that is where to see to it). The strip goes when the work
is done, and nothing on the page moves when it comes or goes. A cutout or a description that
failed says so under the picture, with Try again. A shoe's photos and its drawing for the
figure say the same words while their part is under way.

## Review

`/review`, from "Check them one at a time" when the closet shows the pieces that need a
check, or on Add once a piece just added has been described; "‹ Closet" goes back. Every piece
you add comes here once, new pieces first, and so does any piece with a detail Claude was unsure
of. One piece at a time: its picture, its name to type over, **What is it?** (Claude's guess,
with how sure it was, to change in a sheet), the brand and the price, and under them the details
Claude was unsure of, its guess chosen. "That's right" (or Enter in a box) saves it all at once,
makes what it is your word, and moves to the next; "Skip for now" leaves it for next time. A
price that is not a price is said and nothing is saved. On a computer with a mouse it also says
which keys do the same; on a phone it does not. Pieces kept before 22 November count as checked.

## Add

`/add`. One place for everything. When the files that cut clothes out of photos are not set
up, or did not download, a notice at the top says so (only here: new photos keep their
background until they are in). Take photos with the camera on the page, choose them from
the library, choose a folder, or drop them on the page. JPEG, PNG, WebP, HEIC and AVIF photos
all work, so a photo saved from a shop's page goes in too. Nines asks Claude what each photo
shows (one piece, several pieces, or a view of a shoe) and sorts them; a shoe's photos are
gathered into one shoe. Photos are made smaller in the browser and sent two at a time; a
list shows each one's upload until it is in, then, in the same row, how far Nines has got
with the piece (with the step's mark) and, once described, what Claude called it; it can be
paused, retried and cleared, and survives closing the tab. The list's heading, "Going into your
closet", and its count say what went in; no line above it says it again. In the demo closet one line
says new photos go into the demo, and to use Leave, in the strip above, to add to your own. Offline
the banner at the top says so; Add says only, when photos are still to go, that they carry on by
themselves. Why pieces wait, when it is
something you can see to in Settings, is said once above the rows. The same photo is not added twice. After that the piece is cut
out, described and drawn in the background; you do not have to wait on this screen. Once the
uploads are done and a piece has been described, "Check them one at a time" leads to the review,
to say what each is and give its name, brand and price.

## Several pieces in one photo

`/add/several/<id>`. For a photo of pieces laid out together: Claude draws a box round each
piece, you move, add, join or remove boxes (or draw them yourself), and each box becomes an
item of its own. After each change a line says what it was, with **Undo** (it goes back
through the changes one at a time). A box of Claude's you moved, reshaped or joined has **As
Claude found it**; one you removed is listed under the pieces with **Put back**; and **Back to
what Claude found** puts every box back as Claude found it, dropping boxes you drew. These
appear only once something differs from Claude's answer, and stay after the page is opened
again (Undo does not), until the pieces are added.

## Wardrobe

`/wardrobe`. What to buy and how your clothes are used, on one page. **Worth buying**: what
the closet lacks, found by rule from the clothes, the wears, where you live and how you live,
the three most helpful first and "See all N" for the rest. Each is a closed card: its name, how
much it helps ("Helps a lot") and one line of why. A tap anywhere on its head opens it in place
(nothing above it moves) to every reason (one sentence, then "Why, day by day"), what to look
for with its colours, your pieces it is based on, "Search Google Shopping" (opens Google Shopping
in your browser, searching for "men's", the first colour and the kind of piece, nothing else),
"I'll look for this" and "Not for me" (hide it, and optionally similar ones). "I'll look for
this" puts it on the wishlist and leaves the card where it is, saying "On your wishlist" with
**Undo** (closed, the card says "On your wishlist" instead of its line of why). "Based on…" opens
How you live, the same questions as Settings; once the closet has enough to suggest from and they
are not answered, "Tell it how you live · 1 minute" offers them, with Not now. What holds
suggestions back, the days you ruled out and what you hid are folded at the end of the section.
Swim trunks, shoes made for one sport (tennis, golf, studded boots) and what you wear at home
(pyjamas, lounge pants, robes) are not counted there: a pair of tennis shoes never stands in for
everyday sneakers, nor lounge pants for trousers. **You might like**: three things Claude found on sale from what you wear and love,
not from a gap, each with the shop's picture (a hanger until there is one, and then its name has three lines), its
name (which opens the shop's page in your browser), the shop and price, one line from the closet ("Goes
with 6 of your pieces."), **Save** (onto the wishlist, with the product as its first find, so
its price is checked once a day; Save then reads **✓ Saved**, in the same place, and pressing it takes the
pick off the wishlist again), **More like this** (a look for more like it, which joins
the card, on a pick you saved too; the two are on one line and do not move when you save) and **×**, Not for me (gone for good, with Undo in its place; after three alike,
such as three bright colours, it may offer a line for Your style, kept only when you tap Save
to Your style, with Undo). The newest three show, older ones behind "See earlier ones". Before
the first look it says what it does, with **Look now** (and what a look costs through the API
key, when that is on); with too little to go on it says to wear and rate a few more pieces
and does not search (with an empty closet the card is not shown); while a look runs the card keeps
the room of three picks, so nothing below it moves; the demo closet never searches. **How Nines looks**, folded, says what a
look sends and holds **Look for me each week**, on once you have tapped Look now, off before:
then Nines looks by itself once a week while it is running. Nothing it shows is a product Claude
made up; a week with nothing new says so. The card has two views, **For you** and **On sale**
(remembered on this device), each with its own three, its own Look now and its own sentence for
each state. **On sale** shows things marked down now: Claude starts from the shops you like
(Settings), the brands you wear and rate well, shops you have found things at before, then
smaller makers you may not know, and Nines opens each shop's page itself before showing it (the
price is the page's; a sale that ended, a sold-out product or less than 15% off is left out).
A sale row says its shop, then its prices in the wishlist's words ("Was $120.00, now $84.00 (30%
less)"), the line from the closet, and "Your size is in stock." when the page says so (and only while it does, when only the page said it), or
"Claude read the earlier price from the page." when only Claude did. Save keeps the earlier price
on the wish, so its page shows the drop. Before the first look, with no shops named, it offers
"Name a few shops you like and Nines starts there.", which opens Shops you like in Settings.
**Look for me each week** covers both: once you have looked for sales, Nines looks once a week
for them too, on another day than the other look, and reads each sale's page again once a day; a
sale that ended leaves the card. **Thinking of buying something?** (beside the rest on a computer): Would this work?,
and a **Wishlist** row that opens the wishlist, saying how many things are on it ("3 things", or
"Nothing on it yet") and, when prices went down, how many ("2 prices went down"). **Your nines**: the
nine pieces you wore most over the last 30 days, 90 days or all time (it opens on the first with
nine), as a square of three by three of their pictures (photos or drawings, as Settings says),
each with how many times you wore it and opening the piece. Everything you wore counts, lounge
pants and tennis shoes too. With fewer than nine it shows those and says how many; with nothing
recorded it says so. Its periods are 44 pixels high to tap. **Not worn**: pieces never worn, each to Archive or Keep, under one sentence
that says how many and since when; pieces not worn for a long time in their season are listed
under it only when there are some (never swim trunks, sport shoes or what you wear at home; after
months with nothing recorded it says so instead of listing everything). Then one line on what
your clothes cost you: what you spent this year and on how many pieces, from each piece's price
and date bought, once at least three pieces have both; until then how many pieces have no price
yet (or a price and no date bought), with a link to the piece you wear most, where both are
filled in. **More numbers**, folded: how wears are spread in each kind of clothing, what the
closet is made of, and **What your clothes cost you**: what you spent each year, the closet's cost
per wear, the pieces that have earned their price (worn three times or more, the least per wear
first) and those that have not yet (a price and fewer than three wears), and what the wishlist
would cost at today's prices, said separately for each currency when shops price in more than
one. A piece opens in the Wardrobe
(`/wardrobe/item/<id>`; beside the page on a computer), with "‹ Wardrobe". Offline, it shows
what it last found, marked "Saved earlier today, at 20:06." (the banner at the top says it is
offline).

## Wishlist

`/wardrobe/wishlist`, from the Wishlist row on the Wardrobe or the price banner's "See them";
"‹ Wardrobe" goes back. "Add a link" (a product's page: a new wish made from it, then its page
opens) and "Add by hand" (what you are looking for, and a note), each in a sheet over the list (a
small window under the button on a computer; Cancel or Escape closes it), then a row per wish that opens
its page. A row shows the note, what to look for, or the page it was sent as ("$68.00 at Example
Shop"), and "Down from $68.00 to $54.40" when a price went down, with "That's within your price."
when it is no more than the most you'd pay. With nothing on it: "Your wishlist is empty", "Things
you'd like to buy wait here, and Nines tells you when their price goes down.", and "See what's
worth buying", which opens the Wardrobe. It shows once the wishes are in, without waiting for what
is worth buying. A wish removed from its page leaves a line in its place, "You removed …", with **Undo**,
which puts it back as it was (its finds, prices, codes, the most you'd pay and its note), until you
leave the wishlist, while Nines keeps running. Offline, it shows the copy saved on this device,
marked as saved earlier, and nothing can be added.

## A wish

`/wardrobe/wish/<id>`, from its row on the wishlist; "‹ Wishlist" goes back. A wish made from one
product (a link sent, a pick saved) is headed by the product's whole name (a long name in smaller type, so it
keeps to about four lines), and that find starts at its shop and price. Top to bottom: what to
look for (or "Added by hand"); then what is watched, the pages you sent first, then what Claude found (the oldest
first, so what a later search finds comes after what you have read). Each find is a card read top to bottom:

- **What it is and what it costs.** The shop's picture (when there is one), its name (left out when it is the wish
  itself), the shop, and the price, the strongest thing on the card after the name, with "Sold out" beside it when
  it is. A code at checkout puts the price after it directly under ("$106.20 with code TEST40 at checkout (40%
  off)"), and a price that came down the drop under that ("Was $120.00, now $96.00 (20% less)"). When its page
  could not be read at the last check (the shop turned Nines away, and Claude could not read it either), one quiet
  line under the price says so with the day and that the price shown is the last one read ("Nines couldn't read the
  page on Monday. This is the last price it read."; with no price ever read, only that the page could not be
  read).
- **Whether it works.** The verdict as a heading in its colour, and its reasons as plain sentences under it, for a
  page you sent too once Claude has described it from the page's words; until then one sentence in the same place
  says why it is not checked, such as "Nines checks it against your closet once Claude can describe it." A page
  you sent that neither Nines nor Claude could read what it is (still called by its site's address, said once, as
  its shop) asks for a name in that place: "Nines and Claude couldn't read what this is from its page. Give it a
  name and Nines checks it against your closet.", a box ("What it is called") and **Save**. The wish takes the name
  too when it was still called by the address; the card keeps its height while Claude describes the piece from that
  name, then shows the verdict. What could not be saved is said under the box, and what you typed stays. Until the
  wish has a name, **Find more** is off, saying "Nines doesn't know what this one is called yet, so it can't look
  for more. Give it a name first." under it, and **Search Google Shopping** is not offered.
- **Two buttons.** "See it with your clothes", on a judged find that an outfit can be made with (a sheet over the
  page with up to three outfits of your own pieces and the find, each drawn as worn, to step or swipe through; the
  shop's picture beside the drawing; the names of your pieces, each opening the piece; and one line saying the find
  is drawn from the shop's description, so it shows roughly its shape and colour, not how it really looks, or its
  shape, colour and pattern when it is striped or plaid, which is drawn as a plain, typical stripe or plaid; it is
  drawn as the kind of garment Claude said it is (a chore coat, an overcoat), and a coat or jacket of no known kind
  as one worn open over your layers; nothing is sent to Claude), and "Open in shop".
- **About this find**, closed: the price so far when it changed from one day to another ("The price was … on 3 Nov
  and … yesterday."), "You sent this link" (and "Claude read its price from the page" when it did), what Claude
  saw (the kind's own word, "grey chore coat"), who saw the code ("Nines saw this code on the page." or "Claude saw this code on the page."; nothing when
  you typed it), and two buttons. **Add a code** (or "Change the code") opens a sheet with the code and either "%
  off" or an amount off, Save, "Remove the code" and Cancel. **Stop watching** takes the find away, and with it its
  daily check; it stays in its place saying so, with **Undo**, which puts it back with its price history, until
  you leave the page.

The price after a code is what the drop, the banner, the wishlist row and "within your price" count; a code read
from the page goes when the page stops showing it, and one you typed stays until you remove it. Under the finds,
one quiet line says when the prices were last checked, with a small **Check now** (the pages you sent read by
Nines, the rest by Claude, and a page you sent that is not described yet described by Claude, from its name and
shop when the shop turns Nines away); a page neither Nines nor Claude could read keeps its last price and whether
it could be bought, never "Sold out" for a page nobody could open, and the check ends saying so ("Nines could not
read 1 of the pages today. Its last price is shown." as it ends; each such card then carries its own line, so it
is not said again under Check now); while it checks, or a page you sent is read or described, "Checking the
price…" (or "Nines is reading the page…", "Claude is describing it…") stands in its place, so nothing moves. Then **Set the most you'd pay** (once set, "The most
you'd pay is $150.00." and **Change**), which opens a sheet: one amount and its currency, with Save, Clear and
Cancel; Nines tells you when a price goes down to it or less, and Claude's searches stay under it. A wish that
still has a lowest price from before says so until it is changed. With nothing watched yet, only that button
comes before looking for more. Looking for more is one row of buttons: **Find some** or **Find more** (Claude
searches shops for menswear only, leaving out the pages already on the wish; for a wish made from a link, the same
product at other shops first, then pieces much like it), **Add a link** (a product's page added as a find: Nines
reads its name and price from the page, asks Claude only when the page gives no price, then asks Claude once to
describe it from what the page says; when Nines cannot read its name, the shop turning it away, Claude is asked
once to read the whole page instead: name, shop, picture, price and description) and
**Search Google Shopping** (opens your browser, as on Worth buying, from what to look for, or the wish's name when
it has none). What a search, a check or a page being read says shows under the button that started it ("Claude
is describing it…" while Claude describes a page you sent). One closed **How this works** holds what is true
every day: "Nines checks the price once a day while it's running and tells you when it goes down." (with a price,
"…when it goes down to $150.00 or less."), "A search sends Claude the wish, your style, what you tend to wear, the
brands you own and your size, never a photo or a note." (not in the demo closet, which says instead that it never
searches shops), and, when your plan can't be used, what a search and a price check cost at most with the API
key. Then the note (saved when you leave the box or tap Save note, saying "Saving…", "Saved" or "Didn't save"
with Try again), and **Check one I found** (Would this work? for this wish, to photograph or describe one you
found in a shop; not on a wish made from one of its finds, whose card already says whether it goes with your
clothes), **I bought it** (it leaves the list and Add opens) and **Remove from the list** (back to the wishlist,
where Undo puts it back). Everything on the page is 44 pixels high to tap. Opening the page counts as seeing its
price news. Like the wishlist, it waits only for the wishes.

## Add a link

`/wardrobe/link?url=<a product's page>` (or `text=` or `title=`, whichever holds the link),
which the share sheet opens on Android and in Chrome on a computer, and an iPhone Shortcut
opens (README). "‹ Wishlist" goes to the wishlist. The wishlist's "Add a link" box, filled in with
the link; nothing is added until you tap "Add to the list", which makes the wish and opens its page.
When what was shared holds no link, it says so and the box is empty.

## Would this work?

`/wardrobe/check` (and `/wardrobe/check/wish/<id>` from a wish's "Check one I found"), from the Wardrobe;
"‹ Wardrobe" goes back ("‹ Wish", to the wish's page, when it was opened from a wish). From a wish, the line under
the title says what to do: "Photograph one you found for **the wish**, or describe it, and Nines checks it against
your closet.", and the description starts from what the wish asks for. A piece you might buy, from a photo or described by hand, checked
against the closet by rule. By hand it asks two things first, what kind of piece it is and its main
colour, and answers as soon as both are chosen, with no button to press. The piece is then one line
("Light blue shirt") and the verdict comes straight under it; under the verdict one line says what
was taken as usual until you say more ("checked as a plain smart casual piece for any time of
year"), with **Change what it is** and **More about it** (formality, season, how heavy, pattern,
keeps the rain off, a name), each a sheet over the page (on a computer a small window beside the button,
whole on the screen). Closing one works the answer out again,
the last answer staying in place, dimmed, until the new one is ready. What you
described and the answer stay on this device for the rest of the day, after a reload too, until
**Check another piece**.
The answer says what it goes with, what it repeats (said once: when a reason under the verdict
already names the piece you have like it, "What it repeats" shows only its picture), what it would fill, what
would hold it back, when you would wear it, and example outfits. The example outfits have the
**Pieces / As worn** switch of Today and Trips (the same remembered choice): As worn draws each one
on the figure with the new piece among your own, its pieces named under it, and one line saying the
new piece is drawn from your description (or Claude's description of your photo), so it shows roughly
its shape and colour (and its pattern, when it is striped or plaid: a plain, typical one). Described by hand, its formality can be two levels next to each other, as on
the item page.

## Settings

`/settings`. A short page, shown all at once when the settings are in, in eight groups:

- **Your style**: what Claude reads about how you dress, as lines. The first three show, each
  with where it came from underneath ("Starting rule", "You said this on 12 Nov", "From a
  conversation yesterday", "Your answer today"), and "And 2 more lines." when there are more.
  **Talk to Claude about your style** opens the conversation in a sheet: with nothing said yet
  that day it asks one question the stylist can't tell from your clothes (whether you run warm,
  what you wear for work, colours you never wear, how dressed-up you like weekends, how you
  like things to fit, anything you never wear), answered with a tap, in your own words, or
  skipped, each with Undo, and never asked twice. Anything you write gets a short answer, and
  Claude may offer a line to keep: it goes into Your style only when you tap **Save to Your
  style**, and Undo takes it out again. When Claude can't be reached, or in the demo closet,
  the sheet says so and the box is closed. **See all lines** (or **Change the lines**) opens
  every line, each with **Change** and **Remove** (with Undo), and **Add a line** at the end.
  **Edit the text** opens the whole of it as one text in a sheet. Then the switch **Let Claude
  choose my outfits**. Lines kept from the conversation on Today are added to it too.
- **Everyday**: "Weather for New York" with **Change**, which opens the place search, Use my
  location and today's weather, with what is sent where folded at the end under "What is sent to
  look up the weather", as on Today (the weather is only looked up then; a forecast out of reach
  says so without offering temperatures, which this sheet has no box for); How
  you live with **Edit my answers**; the switch **Show drawings instead of photos**, kept on the
  computer so it holds on every device: the closet, Today, Worn, trips, the Wardrobe and an
  item's page then show a piece's drawing (a piece with no drawing yet shows its photo); the
  laundry switch and laundry day, and **Wears between washes** folded under them. Before the
  drawings switch, **Your sizes**: one line with the sizes saved ("Your sizes: M tops · 32x32
  trousers · 10.5 shoes", or "Your sizes are not saved yet.") and **Change**, which opens a sheet
  with a short box for Tops, Knitwear, Trousers and jeans, Jackets and coats, and Shoes, each saved
  as you leave it ("Saving…", "Saved" or "Didn't save" with Try again). Under an empty box, "The
  size on most of your tops is M." with **Use it**, when your own pieces of that kind say a size.
  **A brand that fits differently** opens a small form (the kind, the brand, your size in it, Save
  and Cancel); each brand kept shows under its kind ("In Example Brand, L") with **Remove**.
  "Find some" tells Claude the size for the wish's kind. After it, **Shops you like**: one line
  naming them ("Shops you like: Example Shop · shop.example", or that you have named none) and
  **Change**, which opens a sheet: a sentence saying Nines starts there when it looks for things on
  sale and tells Claude the names, each shop with **Remove**, and a box with **Add** (a pasted link
  keeps only its site), saved as you go ("Saving…", "Saved" or "Didn't save" with Try again, and
  Nines' sentence when it does not take one). Up to 12. The Wardrobe's On sale view opens it with
  `/settings?open=shops`.
- **Claude**: one line saying how Nines reaches Claude ("Using your Claude plan"), or one red
  sentence and Check again when it can't; **Manage** opens Advanced.
- **Updates**: every fact and action about updates, once each. One line ("Nines 0.9.0 · up to
  date", or "Nines 0.9.1 is ready to install."), then when it last looked ("Last checked today
  at 9:41.") with **Check now** beside it. The answer to Check now comes in under the button, so
  the button does not move: "You have the latest version.", or, when a newer version is found,
  the line above says so and **Install now** with the download's size comes in below. Then what
  is new, folded; the release page; and how the last install went (when a new version did not
  start, the note says why: its port was still in use, it could not open your closet, or the
  older copy did not close). Pressing Check now shows
  "Checking…" on the button; a problem fetching the release shows in a sentence. A copy with no
  updater shows only its version.
- **Other devices** (your phone, or another computer): on the computer. Until Tailscale shares
  Nines, the command to run once; after that one line with the address ("Your phone or another
  computer can open Nines at …") and **Show the QR code** folded under it. While Settings
  is open and the phone is not connected, it checks again every few seconds (every half
  minute when Tailscale is not installed). Under it, on the computer, **Without Tailscale,
  through Cloudflare** is folded: what an address through Cloudflare means, a link to the
  README's steps, the three boxes (your Cloudflare team, the Access application's audience tag,
  Nines' address on Cloudflare) and **Save**, with a sentence saying it is off until all three
  are filled in. Once they are, the fold is titled "Also through Cloudflare, at
  closet.example.com". A wrong value shows the server's sentence under the boxes. Between the two,
  on Windows in the downloaded program, **Keep Nines running**: one line saying whether Windows
  keeps Nines running, whether it starts when the computer turns on or when you sign in, and
  whether it is running now (or why turning it off did not work); while it is off, what it does
  in a few sentences, including that it replaces Start Nines when I log in and that updates then go to the
  copy Windows runs; "Nines answers on port
  N on this computer", and once it is on, that the port no longer changes; then **Keep Nines
  running**, or **Turn this off** (and **Start it again** when it is on but not running). Turning
  it on or off, Windows asks for permission on the computer's screen; turning it on, the window
  closes and opens again onto the copy Windows runs. Turning it off, when that copy had updated itself past
  your program, one sentence says your program is now that version (or, when it could not be replaced, to open
  Nines from Nines' own folder). On a Mac or run from source there is no such
  part. On the phone in Safari, one line on adding Nines to the Home Screen; on Windows, one
  sentence on whether the computer keeps Nines running, and that it is changed on the computer.
  Opened from the Home Screen, only that sentence, or nothing where it does not apply.
- **This device**: on a device that came in from outside, one sentence on how: "This device
  came in through Tailscale as you@example.com" or "…through Cloudflare, signed in as
  you@example.com". Then light, dark or the same as the device, kept on this device. Then a
  closed fold, **Saved copies on this device**: one sentence (this device keeps a copy of your
  closet to show when Nines can't be reached; forgetting it leaves the closet on the computer as
  it is) and **Forget saved copies**, which clears what the screens kept for offline and the
  saved answers and pictures, but not photos waiting to be sent. Not while offline.
- **Your data**: one line on the backups (where they go and the last good one), or that there
  are none yet, with **Choose a backup folder** on the computer.
- **Advanced settings** (a link), then Quit Nines on the computer only.

## Advanced settings

`/settings/advanced`, from the foot of Settings or Manage beside Claude; "‹ Settings" goes
back. Its code loads only when it is opened. In order:

- **Starting Nines**: Start Nines when I log in (computer only; the group is not there on a
  phone).
- **Claude**: one line saying how Nines reaches Claude now ("Using your Claude plan.", or one
  cause in red and what puts it right), with **Check again** beside it. Then **Your Claude
  plan** with its line and a few words on the cost, and **An API key** with its line. With no
  key saved, only the box to paste one, **Save key** and one sentence (where to make one; it is
  checked for free, kept in the keychain and never shown again); the order stays there only
  when the saved one needs a key that is gone. With a key saved: **Replace key** and **Remove
  key**; **Monthly limit (US dollars)**, a short box with **Save limit** beside it, in view,
  and under it this month's spending in a few words ("November: $0.42 of $5.00 spent."); the switch **Allow the API key** (it asks for a limit when the box is
  empty); **Which to use**, a choice of four (your plan first, the key first, only your plan,
  only the key); what the waiting items would cost; and, folded under **Spending so far**, this
  month's requests, the earlier months, why the limit is suggested and how costs are worked out. "This month's limit is reached…" and why Nines stopped using the key
  stay in view. How many items wait to be described, only when some do.
- **Updates**: only the choice of when a new version is installed: by itself, ask first or
  never check, with a sentence on the one chosen. The version, Check now and the last check
  are on Settings.
- **Backups**: "A copy every day to a folder you choose, such as a folder your computer copies to
  the cloud, or a USB drive.", the backup line, the folder (typed on the computer only) and Back up now.
- **Storage**: one line ("Nines uses 2.9 MB for 49 items · 59 GB free on this disk"), then,
  on the computer, where your closet is stored, then what takes the space, folded.
- **Background removal**: a line for each of the two models, saying what it is for (the main
  one cuts out every photo; the second is asked as well for stripes and checks) and how it
  stands: ready, downloading and how far, not downloaded yet, or didn't download and why.
  One that is missing or failed has Download or Try again beside it. Under them, one closed
  fold, **If a download keeps failing**: a sentence saying each set is downloaded from the
  address in its box and that you can type another or put the file in place by hand, then for
  each set its address with **Save** and **Use default** and, on the computer only, where its
  file goes. Only the first when there is no second.
- **The demo closet**: the switch that shows the sample closet instead of yours, last because
  it is rarely wanted once your own clothes are in. While the demo closet shows, the strip at
  the top of every screen has Leave, so the way back is always in sight.

## Things that work the same everywhere

- **When Nines doesn't answer.** A screen whose read fails says what it couldn't load and why, in
  plain words: Nines on your computer can't be reached, or it answered with a fault. **Try again**
  asks once more, for everything the screen waits for. A screen that was already showing something keeps it, under one line saying it
  is from earlier; while the computer can't be reached at all, the offline banner says it once.
- **Dates.** Every date reads the same way: a day as "Thursday 12 Nov" (or "Thu 12 Nov" where room
  is short), a moment as "today at 14:05", "yesterday at 09:41" or "on 3 Nov at 08:00", a line in a
  list as "Today, 14:05", a date on its own as "3 Nov 2026". Times are on the 24-hour clock. The
  date picker's own words are your phone's.
- **Sheets.** Choices that open over the page (from the bottom on a phone, in a box under the
  button on a computer) keep their title and **Done** at the top while the rest scrolls under them.
  Done, Escape or a tap outside closes them.
- **Banners.** What is said at the top of every screen (price news, an update ready, what a restore
  did) holds still: when it arrives after a screen has opened, it shows from the next screen on.
- **Saving.** Changes save as you make them; a toast at the top of the screen says so or says what
  went wrong (one of each at a time), or,
  beside a rating or a wish's note, a line saying "Saving…", "Saved" or "Didn't save" with
  Try again. A save
  still waiting when the page closes is sent as it closes.
- **Offline.** On a phone that cannot reach the computer, the saved closet, trips and
  suggestions are shown and nothing can be changed or added until it is back, except the three things
  you do away from the computer: "I'm wearing this", how an outfit went, and a tick on a packing list.
  Those show as done at once, are kept on this phone (through a reload or the app being closed), and
  are sent in the order you made them, once each, when Nines answers; while they wait, the offline
  banner ends "What you marked is kept on this phone and will be sent when Nines answers." If Nines
  turns one down when it gets it (a piece archived meanwhile, another outfit recorded for that day, a
  trip deleted), a message says what was not recorded and why, and the screen shows what Nines has.
- **Price news.** When a price on your wishlist goes down (to the most you'd pay or less, when you
  set one), a banner at the top of every screen says so once: "A tan rain coat is down to $150.00
  at Example Shop, from $177.00." with See it and Got it, or for several "Prices went down for 3
  things on your wishlist." with See them (the Wardrobe) and Got it. Opening the wish or Got it ends
  it, on every device. News that comes in while you read a screen shows from the next one, and the
  news last told on this device shows as the page opens. It is asked for when the page opens, every half hour and when you come back
  to it; never offline or in the demo closet. The update banner and the offline line sit beside it.
- **The demo closet.** About 50 sample pieces in a closet of its own, opened and left from
  Advanced settings, with a strip at the top while it is open. It is never backed up and never sent
  to Claude.
- **Background removal.** The two files that cut clothes out of photos download by
  themselves when Nines starts, and again after a failure (a minute later, ten minutes
  later, then every hour). A notice on Add says when they are missing or failed, and
  Advanced settings shows how each one stands.
- **When a screen fails.** It says so, with Try again and Reload Nines, and the tab bar
  stays so you can go elsewhere.
- **Work in the background.** Cutting out, describing, measuring a pattern and drawing a
  shoe carry on with the page closed and are picked up again after a restart. Add, the
  closet's tiles and the item page each say what is happening in their own words today
  (*headed for:* one progress line and one set of words).
- **Claude.** Describing, sorting photos, corrections in your words, the stylist and shop
  searches go through your Claude plan or your API key, in the order chosen in Advanced
  settings. The key has a monthly limit; when it is reached, pieces wait and the page says so.
