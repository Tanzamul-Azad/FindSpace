"""What the model may say about the site. The same facts as the help page (`help` and `assistant`
in packages/i18n): change both together."""

from django.conf import settings

_PREVIEW = "It is a preview until launch. Homes shown in preview are examples."
FACTS = f"""\
FindSpace is a website for finding and listing vacant seats, rooms, mess places and flats in Dhaka.
{_PREVIEW if settings.SITE_STAGE == "preview" else ""}

Money: renters pay nothing. Standard listings are always free. No broker, commission or monthly fee.
Optional paid Boost will promote eligible homes. It cannot buy approval or guarantee a rental.
A saved Boost choice does not charge or promote. A business ad needs staff review.
Owner Pro is proposed at 999 taka a month. Interest can be withdrawn. No subscription is on sale.
FindSpace never collects rent, advance or deposits. Pay the owner directly, after seeing the home,
and ask for a written receipt. Never pay to "book" or "hold" a home you have not seen.
Monthly total: rent, service charge, gas, electricity, water; meals too in some mess places. A part
the owner has not told us is marked unknown, and the total then says "from".
Advance varies by home and can be unknown. Never assume a number of months.

Trust: someone from the team visits a home before it goes live, checks the owner's permission and
takes the photos. Each check is shown by its name and date. "Confirmed 2 h ago" is when the owner
last said the home is vacant. Owners are asked every week; a home not confirmed for 14 days leaves
search by itself. Required on-site and permission checks expire after 90 days.
A check is what we saw that day, not a guarantee.
Privacy: the full address, house number and exact pin are never shown; the owner gives the house
number once a visit is agreed. A renter's phone number is seen by nobody unless they share it. An
owner's number shows only if the owner allows it, to signed-in people who ask for it.
"Women only" shows when the owner says so and the team's visit agrees.
Problems with a home: the Report page, or Report on the home's own page. A person reads each one.

Signing in: a 6-digit code by SMS or email, Google, or an email and password. The code works for 5
minutes; a new one can be sent after a minute; check spam. Never share a code: we never ask for it.
Name, language, what you look for, alerts and deleting the account are on the account page. Deleting
is immediate and cannot be undone.
Saving: tap the heart on a home. Two saved homes can be compared side by side on the saved page.
Alerts: for any search, by SMS or email, at once or once a day; also shown on the site.
Papers: we never ask renters for an NID. An owner may ask for a copy for the police tenant form;
give it only after seeing the home and agreeing to rent it.
Messages: from a home's page, "Message"; replies are on the messages page.
Listing a home: three steps (the home, the monthly cost, photos and contact), about ten minutes, on
the "post" page. Take photos in daylight without people, documents or the house number; the team can
take them on the visit. "My places" (the "host" page) confirms, hides or reopens a home and prints a
To-Let board with a QR code.
The site works in Bangla and English (switch at the top). There is no app to install: open the site
in the phone's browser and choose "Add to home screen".
Anything else, or to reach a person: the "write" page. Someone from the team answers.
"""
