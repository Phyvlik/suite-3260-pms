# CIS 3260 Group 12
# Vivek Patel and Michelle Chavez
#
# reset_data.py
# Puts data/rooms.txt and data/bookings.txt back to the demo's starting
# state, so we can practice the demo and then start over:
#
#     python reset_data.py
#
# Every date is worked out from today's date, so the demo tells the same
# story whatever day we run it:
#   - one guest arriving today and two guests departing today
#   - four guests in house, including a 6-night stay
#   - a busy weekend (the first Friday at least 6 days away) that is over
#     80% booked Friday, Saturday, and Sunday, so the high-demand pricing shows up
#   - two more weekend stays the week after
#   - room 303 out of order (OOO)
# Every guest is made up and every phone number is a fake 555 number.
#
# The website on Vercel also calls writeDemoData() when it starts, so the
# live demo always starts from that day's date.

import FileManager
import HotelFunctions

ROOMS_FILE = "data/rooms.txt"
BOOKINGS_FILE = "data/bookings.txt"

# Each room: number, type, nightly rate, status code for today
ROOMS = [
    ["101", "Single", 109.00, "VC"],    # cleaned after yesterday's check-out
    ["102", "Single", 109.00, "OC"],    # Maria Lopez in house
    ["103", "Double", 149.00, "VC"],
    ["104", "Double", 149.00, "INS"],
    ["201", "Single", 115.00, "OD"],    # James Carter departing today
    ["202", "Double", 155.00, "VC"],
    ["203", "Double", 155.00, "INS"],   # ready for Daniel Kim, arriving today
    ["204", "Suite", 249.00, "OD"],     # Elena Novak in house
    ["301", "Double", 165.00, "VC"],
    ["302", "Suite", 279.00, "VC"],
    ["303", "Suite", 279.00, "OOO"],
    ["304", "Suite", 299.00, "OC"],     # Aisha Rahman departing today
]

# Each booking: name, phone, room, start from, days after that, nights, checkedIn
#   start from is "today", "busyFriday" (the busy weekend), or "nextFriday" (a week later)
# The order matters: line 1 is S32-10481, line 2 is S32-10482, and so on.
BOOKINGS = [
    ["Maria Lopez",    "4045550101", "102", "today", -2, 6, "yes"],   # long stay, in house
    ["James Carter",   "6785550102", "201", "today", -1, 1, "yes"],   # departing today
    ["Aisha Rahman",   "4705550103", "304", "today", -3, 3, "yes"],   # departing today
    ["Daniel Kim",     "4045550104", "203", "today", 0, 2, "no"],     # arriving today
    ["Priya Shah",     "7705550105", "301", "today", -4, 3, "out"],   # finished stay
    ["Elena Novak",    "6785550106", "204", "today", -1, 3, "yes"],   # in house
    ["Vivek Patel",    "4045550147", "101", "today", -3, 2, "out"],   # S32-10487, finished stay
    ["Thomas Reed",    "4045550107", "104", "today", 2, 3, "no"],
    ["Grace Okafor",   "7705550108", "202", "today", 1, 3, "no"],
    # The busy weekend: 9 of the 11 sellable rooms Friday to Monday (81.8%)
    ["Olivia Brooks",  "4045550109", "101", "busyFriday", 0, 3, "no"],
    ["Marcus Bell",    "6785550110", "102", "busyFriday", 0, 3, "no"],
    ["Sofia Ramirez",  "4705550111", "103", "busyFriday", 0, 3, "no"],
    ["Noah Fischer",   "4045550112", "104", "busyFriday", 0, 4, "no"],
    ["Hannah Lee",     "7705550113", "201", "busyFriday", 0, 3, "no"],
    ["Ethan Walsh",    "6785550114", "202", "busyFriday", 0, 3, "no"],
    ["Chloe Martin",   "4045550115", "203", "busyFriday", 0, 3, "no"],
    ["Samuel Adeyemi", "4705550116", "301", "busyFriday", 0, 3, "no"],
    ["Liam Connor",    "7705550117", "304", "busyFriday", 0, 3, "no"],
    # The weekend after
    ["Ava Thompson",   "4045550118", "302", "nextFriday", 0, 2, "no"],
    ["Mei Chen",       "6785550119", "204", "nextFriday", 0, 2, "no"],
]


def findBusyFriday(today):
    # The first Friday at least 6 days from today. Starting 6 days out keeps
    # the busy weekend clear of the stays that are counted from today.
    # A Friday is a weekend night whose day before (Thursday) is not.
    day = HotelFunctions.addDays(today, 6)
    while not (HotelFunctions.isWeekendNight(day)
               and not HotelFunctions.isWeekendNight(HotelFunctions.addDays(day, -1))):
        day = HotelFunctions.addDays(day, 1)
    return day


def buildBookings(today):
    # Turns the BOOKINGS table into real booking rows with dates
    busyFriday = findBusyFriday(today)
    nextFriday = HotelFunctions.addDays(busyFriday, 7)
    bookings = []
    for row in BOOKINGS:
        if row[3] == "busyFriday":
            start = busyFriday
        elif row[3] == "nextFriday":
            start = nextFriday
        else:
            start = today
        checkIn = HotelFunctions.addDays(start, row[4])
        checkOut = HotelFunctions.addDays(checkIn, row[5])
        bookings.append([row[0], row[1], row[2], checkIn, checkOut, row[6]])
    return bookings


def writeDemoData(roomsFile, bookingsFile, today):
    # Writes the demo rooms and bookings, with dates counted from today
    rooms = []
    for room in ROOMS:
        rooms.append(list(room))
    bookings = buildBookings(today)

    FileManager.saveRooms(roomsFile, rooms)
    FileManager.saveBookings(bookingsFile, bookings)
    return [rooms, bookings]


def main():
    today = HotelFunctions.getToday()
    rooms, bookings = writeDemoData(ROOMS_FILE, BOOKINGS_FILE, today)

    busyFriday = findBusyFriday(today)
    print("Demo data reset for " + HotelFunctions.formatDate(today) + ": "
          + str(len(rooms)) + " rooms and " + str(len(bookings)) + " bookings.")
    print("Busy weekend: " + HotelFunctions.formatDate(busyFriday) + " to "
          + HotelFunctions.formatDate(HotelFunctions.addDays(busyFriday, 3))
          + " (over 80% booked, high-demand pricing).")


# Only reset when this file is run, not when app.py imports it
if __name__ == "__main__":
    main()
