# CIS 3260 Group 12
# Vivek Patel and Michelle Chavez
#
# HotelFunctions.py
# All of the hotel's rules live here: availability, pricing, bills,
# check-in, check-out, guest search, room status, and the daily report.
#
# How the data is stored (only lists, no classes or dictionaries):
#   rooms    - 2D list, each room is [number, type, rate, status]
#              example: ["101", "Single", 109.0, "VC"]
#              status is a housekeeping code (see STATUS_CODES below)
#   bookings - 2D list, each booking is [name, phone, room, checkIn, checkOut, checkedIn]
#              example: ["Maria Lopez", "4045551234", "102", "2026-12-03", "2026-12-07", "yes"]
#              checkedIn is "no" (reserved), "yes" (staying now), or "out" (stay finished)
#
# Dates are always strings written as YYYY-MM-DD.
#
# Many tasks have two versions:
#   1. A "helper" that takes parameters and returns a result. It never uses
#      input() or print(), so the Flask website can use it too.
#   2. A terminal version (bookRoom, checkIn, checkOut, ...) that asks the
#      user with input(), calls the helper, and prints the result.
#
# Helpers that change data return an error message string.
# An empty string "" means everything worked.

# Extra skill: outside class - the datetime module, used for today's date,
# counting nights, and finding weekend nights
from datetime import date, datetime, timedelta


# ---------------------------------------------------------------
# Settings
# ---------------------------------------------------------------

TAX_RATE = 0.08          # 8% hotel tax
SURCHARGE = 0.15         # 15% extra on weekend nights or when the hotel is busy
BUSY_OCCUPANCY = 80      # the hotel is "busy" when more than 80% of rooms are occupied
SEARCH_DAYS = 60         # how far ahead findAlternatives looks for an open date range
CONFIRMATION_PREFIX = "S32"   # confirmation numbers look like S32-10482
CONFIRMATION_START = 10481   # the first booking is S32-10481, the next S32-10482, ...

# Room status codes used by hotel front desks and housekeeping.
# Two lists that line up: STATUS_NAMES[i] explains STATUS_CODES[i].
STATUS_CODES = ["VC", "VD", "OC", "OD", "INS", "OOO"]
STATUS_NAMES = ["Vacant clean", "Vacant dirty", "Occupied clean",
                "Occupied dirty", "Inspected", "Out of order"]
VALID_STATUSES = STATUS_CODES


# ---------------------------------------------------------------
# Small helpers for dates, money, and phone numbers
# ---------------------------------------------------------------

def getToday():
    # Returns today's date as a "YYYY-MM-DD" string
    # Extra skill: outside class - datetime module
    return date.today().strftime("%Y-%m-%d")


def isValidDate(text):
    # Returns True if text is a real calendar date written as YYYY-MM-DD
    if len(text) != 10:
        return False
    # Extra skill: outside class - try/except validation with datetime
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def toDate(text):
    # Turns "2026-12-05" into a date object so we can do math with it
    # Extra skill: outside class - datetime module
    return datetime.strptime(text, "%Y-%m-%d").date()


def addDays(dateText, days):
    # Returns the date that is "days" days after dateText, like
    # addDays("2026-12-30", 3) -> "2027-01-02"
    # Extra skill: outside class - timedelta from the datetime module
    newDate = toDate(dateText) + timedelta(days=days)
    return newDate.strftime("%Y-%m-%d")


def formatDate(dateText):
    # Turns "2026-12-05" into "12/05/26", the short style the front desk uses
    if not isValidDate(dateText):
        return dateText
    return dateText[5:7] + "/" + dateText[8:10] + "/" + dateText[2:4]


def isWeekendNight(dateText):
    # Friday and Saturday nights are weekend nights
    # weekday() gives Monday = 0 ... Friday = 4, Saturday = 5, Sunday = 6
    day = toDate(dateText).weekday()
    if day == 4 or day == 5:
        return True
    else:
        return False


def getNextDays(startDate, days):
    # Returns a list of date strings, starting at startDate
    # getNextDays("2026-12-05", 3) -> ["2026-12-05", "2026-12-06", "2026-12-07"]
    dates = []
    for i in range(days):
        dates.append(addDays(startDate, i))
    return dates


def money(amount):
    # Turns 1234.5 into "$1,234.50"
    return "$" + format(amount, ",.2f")


def cleanPhone(phone):
    # Keeps only the digits, so "(404) 555-1234" becomes "4045551234"
    digits = ""
    for character in phone:
        if character.isdigit():
            digits = digits + character
    return digits


def findRoom(rooms, roomNum):
    # Returns the position of the room in the rooms list, or -1 if it is not there
    for i in range(len(rooms)):
        if rooms[i][0] == roomNum:
            return i
    return -1


# ---------------------------------------------------------------
# Room status codes
# ---------------------------------------------------------------

def describeRoomStatus(code):
    # Turns a code like "VD" into words like "Vacant dirty"
    for i in range(len(STATUS_CODES)):
        if STATUS_CODES[i] == code:
            return STATUS_NAMES[i]
    return code


def isOccupiedStatus(status):
    # OC and OD both mean a guest is in the room
    if status == "OC" or status == "OD":
        return True
    else:
        return False


def isReadyStatus(status):
    # A vacant room is ready for a new guest when it is clean or inspected
    if status == "VC" or status == "INS":
        return True
    else:
        return False


def getRoomsToClean(rooms):
    # Rooms housekeeping still needs to service (vacant dirty or occupied dirty)
    matches = []
    for room in rooms:
        if room[3] == "VD" or room[3] == "OD":
            matches.append(room)
    return matches


def getReadyRooms(rooms):
    # Vacant rooms that are clean or inspected, ready to sell right now
    matches = []
    for room in rooms:
        if isReadyStatus(room[3]):
            matches.append(room)
    return matches


def countSellableRooms(rooms):
    # Every room except the ones that are out of order
    count = 0
    for room in rooms:
        if room[3] != "OOO":
            count = count + 1
    return count


# ---------------------------------------------------------------
# Availability
# ---------------------------------------------------------------

def datesOverlap(in1, out1, in2, out2):
    # Two stays overlap if each one starts before the other one ends.
    # YYYY-MM-DD strings can be compared like normal strings, because
    # "2026-12-05" < "2026-12-10" gives the same answer as the calendar.
    # The check-out day is not a night, so a stay ending on the 5th does
    # NOT clash with a new stay starting on the 5th.
    if in1 < out2 and in2 < out1:
        return True
    else:
        return False


def isAvailable(bookings, roomNum, checkIn, checkOut):
    # Returns True if nobody else has this room for any of these nights
    for booking in bookings:
        # Only look at bookings for the same room that are not finished yet
        if booking[2] == roomNum and booking[5] != "out":
            if datesOverlap(checkIn, checkOut, booking[3], booking[4]):
                return False
    return True


def getAvailableRooms(rooms, bookings, checkIn, checkOut):
    # Returns a list of every room that is free for these dates
    available = []
    for room in rooms:
        if room[3] != "OOO" and isAvailable(bookings, room[0], checkIn, checkOut):
            available.append(room)
    return available


def findAlternatives(rooms, bookings, roomNum, checkIn, checkOut):
    # Smart suggestions for when the requested room is already taken.
    # Returns a list with 3 parts:
    #   [sameTypeRooms, nextCheckIn, nextCheckOut]
    #      sameTypeRooms - other rooms of the same type that are free for these dates
    #      nextCheckIn, nextCheckOut - the next time the requested room is free for
    #                                  the same number of nights ("" if none in 60 days)
    roomIndex = findRoom(rooms, roomNum)
    if roomIndex == -1:
        return [[], "", ""]
    roomType = rooms[roomIndex][1]

    # 1. Other rooms of the same type that are open for the same dates
    sameTypeRooms = []
    for room in rooms:
        if room[1] == roomType and room[0] != roomNum and room[3] != "OOO":
            if isAvailable(bookings, room[0], checkIn, checkOut):
                sameTypeRooms.append(room)

    # 2. Move the stay forward one day at a time until the requested room is free
    nights = countNights(checkIn, checkOut)
    nextCheckIn = ""
    nextCheckOut = ""
    tryCheckIn = addDays(checkIn, 1)
    for i in range(SEARCH_DAYS):
        tryCheckOut = addDays(tryCheckIn, nights)
        if isAvailable(bookings, roomNum, tryCheckIn, tryCheckOut):
            nextCheckIn = tryCheckIn
            nextCheckOut = tryCheckOut
            break
        tryCheckIn = addDays(tryCheckIn, 1)

    return [sameTypeRooms, nextCheckIn, nextCheckOut]


def printAlternatives(rooms, bookings, roomNum, checkIn, checkOut):
    # Terminal helper: prints the suggestions from findAlternatives
    alternatives = findAlternatives(rooms, bookings, roomNum, checkIn, checkOut)
    sameTypeRooms = alternatives[0]
    print("Room 404: not found")
    if len(sameTypeRooms) > 0:
        print("These rooms of the same type are open for those dates:")
        for room in sameTypeRooms:
            print("  Room " + room[0] + "  " + room[1] + "  " + money(room[2]) + " per night")
    else:
        print("No other rooms of that type are open for those dates.")
    if alternatives[1] != "":
        print("Room " + roomNum + " is next open from " + alternatives[1] + " to " + alternatives[2] + ".")
    else:
        print("Room " + roomNum + " is not open for that many nights in the next " + str(SEARCH_DAYS) + " days.")


def getCalendarBars(bookings, roomNum, startDate, days):
    # Finds the bookings to draw on the availability calendar for one room.
    # The calendar shows "days" nights starting at startDate.
    # Returns a 2D list, one row per bar:
    #   [bookingPosition, startColumn, nightsShown, startsBefore, endsAfter]
    #   startColumn is 0 for the first night on the calendar.
    #   startsBefore / endsAfter are True when the stay runs past the calendar edge.
    endDate = addDays(startDate, days)
    bars = []
    for i in range(len(bookings)):
        booking = bookings[i]
        if booking[2] == roomNum and booking[5] != "out":
            # Same overlap rule that blocks double bookings
            if datesOverlap(booking[3], booking[4], startDate, endDate):
                # Cut the stay down to the part that fits on the calendar
                firstNight = booking[3]
                if firstNight < startDate:
                    firstNight = startDate
                lastDay = booking[4]
                if lastDay > endDate:
                    lastDay = endDate
                startColumn = countNights(startDate, firstNight)
                nightsShown = countNights(firstNight, lastDay)
                bars.append([i, startColumn, nightsShown, booking[3] < startDate, booking[4] > endDate])
    return bars


# ---------------------------------------------------------------
# Occupancy, nights, and pricing
# ---------------------------------------------------------------

def getTonightStays(rooms, bookings, businessDate):
    # Positions of the bookings staying the night of businessDate:
    #   checkIn <= businessDate < checkOut
    # A guest arriving that day counts. A guest departing that day doesn't,
    # because they don't sleep here that night. Finished stays ("out") and
    # bookings in out-of-order rooms are left out.
    stays = []
    for i in range(len(bookings)):
        booking = bookings[i]
        if booking[5] != "out" and booking[3] <= businessDate and businessDate < booking[4]:
            roomIndex = findRoom(rooms, booking[2])
            if roomIndex != -1 and rooms[roomIndex][3] != "OOO":
                stays.append(i)
    return stays


def calculateOccupancy(rooms, bookings, businessDate):
    # Returns the percent of sellable rooms booked for the night of
    # businessDate, like 27.3. Out-of-order rooms can't be sold, so they are
    # left out of the total (the way hotels report it). The dashboard,
    # Night Audit, Housekeeping, pricing, and the forecast all use this.
    sellable = countSellableRooms(rooms)
    if sellable == 0:
        return 0
    return round(len(getTonightStays(rooms, bookings, businessDate)) / sellable * 100, 1)


def calculateRoomRevenue(rooms, bookings, businessDate):
    # Room revenue (before tax) for the night of businessDate: that night's
    # rate for every stay, using the same smart pricing as the folios
    revenue = 0
    for i in getTonightStays(rooms, bookings, businessDate):
        room = rooms[findRoom(rooms, bookings[i][2])]
        revenue = revenue + getNightRate(room, rooms, bookings, businessDate)
    return round(revenue, 2)


def calculateADR(rooms, bookings, businessDate):
    # ADR (average daily rate) = room revenue / rooms sold that night
    sold = len(getTonightStays(rooms, bookings, businessDate))
    if sold == 0:
        return 0
    return round(calculateRoomRevenue(rooms, bookings, businessDate) / sold, 2)


def calculateRevPAR(rooms, bookings, businessDate):
    # RevPAR (revenue per available room) = room revenue / rooms that can be sold.
    # It always equals ADR x occupancy.
    sellable = countSellableRooms(rooms)
    if sellable == 0:
        return 0
    return round(calculateRoomRevenue(rooms, bookings, businessDate) / sellable, 2)


def countNights(checkIn, checkOut):
    # Number of nights between two dates
    # Extra skill: outside class - subtracting datetime dates
    difference = toDate(checkOut) - toDate(checkIn)
    return difference.days


def countWeekendNights(checkIn, checkOut):
    # Counts the Friday and Saturday nights in a stay
    nights = countNights(checkIn, checkOut)
    night = checkIn
    weekendNights = 0
    for i in range(nights):
        if isWeekendNight(night):
            weekendNights = weekendNights + 1
        night = addDays(night, 1)
    return weekendNights


def getRate(room, rooms, bookings, isWeekend):
    # Smart pricing: the nightly rate goes up 15% on a weekend night,
    # or when more than 80% of the hotel is occupied tonight.
    # The 15% is only added once, even if both are true.
    rate = room[2]
    if isWeekend or calculateOccupancy(rooms, bookings, getToday()) > BUSY_OCCUPANCY:
        rate = rate + rate * SURCHARGE
    return round(rate, 2)


def isBusyNight(rooms, bookings, roomNum, night):
    # High demand: the hotel is over 80% occupied tonight, or this night
    # is over 80% booked. The room being priced counts as taken (the guest
    # will be in it), so the quote before booking and the folio after
    # booking always agree.
    if calculateOccupancy(rooms, bookings, getToday()) > BUSY_OCCUPANCY:
        return True
    sellable = countSellableRooms(rooms)
    if sellable == 0:
        return False
    taken = len(getTonightStays(rooms, bookings, night))
    if isAvailable(bookings, roomNum, night, addDays(night, 1)):
        # This stay isn't in the bookings list yet (a new quote), so add it
        taken = taken + 1
    return taken / sellable * 100 > BUSY_OCCUPANCY


def getNightRate(room, rooms, bookings, night):
    # The rate for one night in this room.
    # getRate adds 15% for a weekend night (or when the hotel is busy tonight).
    # A night that is over 80% booked gets the same 15%, still only added once.
    rate = getRate(room, rooms, bookings, isWeekendNight(night))
    if rate == room[2] and isBusyNight(rooms, bookings, room[0], night):
        rate = round(room[2] + room[2] * SURCHARGE, 2)
    return rate


def calculateBill(nights, rate):
    # Returns [subtotal, tax, total] for a number of nights at one rate
    subtotal = round(nights * rate, 2)
    tax = round(subtotal * TAX_RATE, 2)
    total = round(subtotal + tax, 2)
    return [subtotal, tax, total]


def quoteStay(room, rooms, bookings, checkIn, checkOut):
    # Works out the full price of a stay.
    # Each night is either at the regular rate, or 15% higher (a weekend
    # night or a high-demand night), so we bill each group separately and
    # add them together.
    #
    # Returns a list:
    #   [nights, regularNights, regularRate, adjustedNights, adjustedRate, subtotal, tax, total]
    #      0          1              2              3              4          5      6     7
    nights = countNights(checkIn, checkOut)
    regularRate = room[2]
    adjustedRate = round(room[2] + room[2] * SURCHARGE, 2)
    regularNights = 0
    adjustedNights = 0
    for charge in getNightlyCharges(room, rooms, bookings, checkIn, checkOut):
        if charge[3] > charge[1]:
            adjustedNights = adjustedNights + 1
        else:
            regularNights = regularNights + 1

    regularBill = calculateBill(regularNights, regularRate)
    adjustedBill = calculateBill(adjustedNights, adjustedRate)

    subtotal = round(regularBill[0] + adjustedBill[0], 2)
    tax = round(regularBill[1] + adjustedBill[1], 2)
    total = round(regularBill[2] + adjustedBill[2], 2)

    return [nights, regularNights, regularRate, adjustedNights, adjustedRate, subtotal, tax, total]


def getBookingBill(rooms, bookings, index):
    # Returns the quoteStay list for an existing booking.
    # Guests are billed for the nights they booked.
    booking = bookings[index]
    roomIndex = findRoom(rooms, booking[2])
    if roomIndex == -1:
        return [0, 0, 0, 0, 0, 0, 0, 0]
    return quoteStay(rooms[roomIndex], rooms, bookings, booking[3], booking[4])


def printQuote(quote):
    # Prints a bill made by quoteStay in a neat format
    print("  Nights:", quote[0])
    if quote[1] > 0:
        print("  " + str(quote[1]) + " night(s) at the regular rate, " + money(quote[2]))
    if quote[3] > 0:
        print("  " + str(quote[3]) + " night(s) at +15% (weekend or high demand), " + money(quote[4]))
    print("  Subtotal: " + money(quote[5]))
    print("  Tax (8%): " + money(quote[6]))
    print("  Total:    " + money(quote[7]))


# ---------------------------------------------------------------
# Invoices
# ---------------------------------------------------------------

def getConfirmationNumber(bookings, index):
    # Every booking gets a confirmation number from its position in the
    # bookings list: the first is S32-10481, the second S32-10482, and so on.
    # Bookings are never removed from the list, so the number never changes.
    return CONFIRMATION_PREFIX + "-" + str(CONFIRMATION_START + index)


def getNightlyCharges(room, rooms, bookings, checkIn, checkOut):
    # One folio line for every night of the stay.
    # Returns a 2D list, one row per night:
    #   [night, baseRate, reason, rateCharged]
    #   reason explains any +15% ("Weekend", "High demand", or both), or "" if none
    charges = []
    night = checkIn
    for i in range(countNights(checkIn, checkOut)):
        weekend = isWeekendNight(night)
        busy = isBusyNight(rooms, bookings, room[0], night)
        rate = getNightRate(room, rooms, bookings, night)
        if weekend and busy:
            reason = "Weekend, high demand"
        elif busy:
            reason = "High demand"
        elif weekend:
            reason = "Weekend"
        else:
            reason = ""
        charges.append([night, room[2], reason, rate])
        night = addDays(night, 1)
    return charges


def summarizeCharges(charges):
    # Adds up the nightly charges for the invoice.
    # Returns [baseTotal, weekendExtra, demandExtra]
    #   baseTotal    - every night at the room's normal rate
    #   weekendExtra - the extra 15% on weekend nights
    #   demandExtra  - the extra 15% because the hotel was over 80% full
    #                  (a weekend night when the hotel is busy counts here,
    #                   because the 15% is only added once)
    baseTotal = 0
    weekendExtra = 0
    demandExtra = 0
    for charge in charges:
        baseTotal = baseTotal + charge[1]
        extra = charge[3] - charge[1]
        if "demand" in charge[2]:
            demandExtra = demandExtra + extra
        elif charge[2] == "Weekend":
            weekendExtra = weekendExtra + extra
    return [round(baseTotal, 2), round(weekendExtra, 2), round(demandExtra, 2)]


def getBookingCharges(rooms, bookings, index):
    # Returns the nightly charges for an existing booking
    booking = bookings[index]
    roomIndex = findRoom(rooms, booking[2])
    if roomIndex == -1:
        return []
    return getNightlyCharges(rooms[roomIndex], rooms, bookings, booking[3], booking[4])


def printCharges(charges):
    # Prints one line per night for the terminal invoice
    for charge in charges:
        line = "  " + charge[0] + "  " + money(charge[3]).rjust(9)
        if charge[2] != "":
            line = line + "  (" + charge[2] + " +15%)"
        print(line)


# ---------------------------------------------------------------
# Booking a room
# ---------------------------------------------------------------

def validateBooking(rooms, bookings, name, phone, roomNum, checkIn, checkOut, today):
    # Checks a new booking. Returns "" if it is OK, or a message saying what is wrong.
    name = name.strip()
    roomNum = roomNum.strip()

    if name == "":
        return "Please enter the guest's name."
    if "," in name:
        return "The guest's name can't contain a comma."
    if len(cleanPhone(phone)) != 10:
        return "Please enter a 10-digit phone number."
    if not isValidDate(checkIn) or not isValidDate(checkOut):
        return "Please enter dates as YYYY-MM-DD, for example 2026-12-05."
    if checkIn < today:
        return "The check-in date can't be in the past."
    if checkOut <= checkIn:
        return "The check-out date must be after the check-in date."
    if countNights(checkIn, checkOut) > 30:
        return "Stays are limited to 30 nights."
    if findRoom(rooms, roomNum) == -1:
        return "Room " + roomNum + " doesn't exist."
    if rooms[findRoom(rooms, roomNum)][3] == "OOO":
        return "Room " + roomNum + " is out of order and can't be booked."

    # Rule: block double bookings
    if not isAvailable(bookings, roomNum, checkIn, checkOut):
        return ("Room " + roomNum + " is already booked for some of the nights from "
                + formatDate(checkIn) + " to " + formatDate(checkOut) + ".")

    return ""


def addBooking(bookings, name, phone, roomNum, checkIn, checkOut):
    # Adds a new reservation. Call validateBooking first!
    bookings.append([name.strip(), cleanPhone(phone), roomNum.strip(), checkIn, checkOut, "no"])


def bookRoom(rooms, bookings):
    # Terminal version: asks for the details, shows the price, then books
    print("\n--- Book a Room ---")
    checkIn = input("Check-in date (YYYY-MM-DD): ").strip()
    checkOut = input("Check-out date (YYYY-MM-DD): ").strip()

    if not isValidDate(checkIn) or not isValidDate(checkOut):
        print("Please enter dates as YYYY-MM-DD, for example 2026-12-05.")
        return
    if checkOut <= checkIn:
        print("The check-out date must be after the check-in date.")
        return

    # Show the rooms that are free for those dates
    available = getAvailableRooms(rooms, bookings, checkIn, checkOut)
    if len(available) == 0:
        print("Sorry, every room is booked for those dates.")
        return
    print("\nRooms open for those dates:")
    for room in available:
        print("  Room " + room[0] + "  " + room[1].ljust(7) + "  " + money(room[2]) + " per night")

    roomNum = input("\nRoom number: ").strip()
    name = input("Guest name: ").strip()
    phone = input("Phone number: ").strip()

    error = validateBooking(rooms, bookings, name, phone, roomNum, checkIn, checkOut, getToday())
    if error != "":
        print("Booking not made: " + error)
        # If the room is taken, suggest other rooms and other dates
        if findRoom(rooms, roomNum) != -1 and not isAvailable(bookings, roomNum, checkIn, checkOut):
            printAlternatives(rooms, bookings, roomNum, checkIn, checkOut)
        return

    # Show the price before confirming
    room = rooms[findRoom(rooms, roomNum)]
    quote = quoteStay(room, rooms, bookings, checkIn, checkOut)
    print("\nPrice for room " + roomNum + ":")
    printQuote(quote)

    answer = input("\nConfirm this booking? (y/n): ").strip().lower()
    if answer == "y":
        addBooking(bookings, name, phone, roomNum, checkIn, checkOut)
        print("Booked! " + name + " has room " + roomNum + " from " + checkIn + " to " + checkOut + ".")
        print("Confirmation number: " + getConfirmationNumber(bookings, len(bookings) - 1))
    else:
        print("Booking cancelled.")


# ---------------------------------------------------------------
# Finding guests
# ---------------------------------------------------------------

def findBookings(bookings, searchText):
    # Returns a list of positions of bookings that match the search.
    # A match is:
    #   - a room number that is exactly the same, or
    #   - a confirmation number, with or without "S32-" (S32-10482 or 10482), or
    #   - a name that contains the search text
    # Upper/lower case does not matter. An empty search returns every booking.
    searchText = searchText.strip().lower()
    matches = []
    for i in range(len(bookings)):
        name = bookings[i][0].lower()
        room = bookings[i][2]
        confirmation = getConfirmationNumber(bookings, i).lower()
        if (searchText == "" or searchText == room or searchText in name
                or searchText == confirmation or CONFIRMATION_PREFIX.lower() + "-" + searchText == confirmation):
            matches.append(i)
    return matches


def describeStatus(checkedIn):
    # Turns "no" / "yes" / "out" into words people understand
    if checkedIn == "yes":
        return "In-House"
    elif checkedIn == "out":
        return "Checked Out"
    else:
        return "Reserved"


def printBookings(bookings, indexes):
    # Prints a numbered list of bookings
    number = 1
    for i in indexes:
        booking = bookings[i]
        print("  " + str(number) + ". " + booking[0].ljust(18) + " Room " + booking[2] + "  "
              + booking[3] + " to " + booking[4] + "  " + describeStatus(booking[5]))
        number = number + 1


def chooseBooking(bookings, indexes):
    # Terminal helper: lets the user pick one booking from a list.
    # Returns the booking's position, or -1 if nothing was picked.
    if len(indexes) == 1:
        return indexes[0]
    printBookings(bookings, indexes)
    choice = input("Which one? (1-" + str(len(indexes)) + "): ").strip()
    if choice.isdigit() and int(choice) >= 1 and int(choice) <= len(indexes):
        return indexes[int(choice) - 1]
    print("That is not one of the choices.")
    return -1


def searchGuest(bookings):
    # Terminal version: search for a guest by name or room number
    print("\n--- Search Guests ---")
    searchText = input("Guest name or room number: ")
    matches = findBookings(bookings, searchText)
    if len(matches) == 0:
        print("No bookings found.")
    else:
        print("Found " + str(len(matches)) + " booking(s):")
        printBookings(bookings, matches)
        for i in matches:
            print("  " + bookings[i][0] + " - phone " + bookings[i][1])


# ---------------------------------------------------------------
# Check in and check out
# ---------------------------------------------------------------

def checkInGuest(rooms, bookings, index, today):
    # Checks a guest in. Returns "" if it worked, or an error message.
    booking = bookings[index]

    if booking[5] == "yes":
        return booking[0] + " is already checked in."
    if booking[5] == "out":
        return booking[0] + "'s stay is already finished."
    if today < booking[3]:
        return booking[0] + "'s reservation starts on " + formatDate(booking[3]) + ", so they can't check in yet."
    if today >= booking[4]:
        return booking[0] + "'s check-out date (" + formatDate(booking[4]) + ") has already passed."

    roomIndex = findRoom(rooms, booking[2])
    if roomIndex == -1:
        return "Room " + booking[2] + " doesn't exist."
    status = rooms[roomIndex][3]
    if isOccupiedStatus(status):
        return "Room " + booking[2] + " is still occupied (" + status + ")."
    if status == "VD":
        return "Room " + booking[2] + " is vacant dirty (VD). Housekeeping must clean it first."
    if status == "OOO":
        return "Room " + booking[2] + " is out of order (OOO). Move the guest to another room."

    # The room is VC or INS, so the guest can go in
    booking[5] = "yes"
    rooms[roomIndex][3] = "OC"
    return ""


def checkOutGuest(rooms, bookings, index):
    # Checks a guest out. Returns "" if it worked, or an error message.
    # Get the bill with getBookingBill BEFORE calling this.
    booking = bookings[index]

    if booking[5] != "yes":
        return booking[0] + " is not checked in."

    booking[5] = "out"
    roomIndex = findRoom(rooms, booking[2])
    if roomIndex != -1:
        # The room needs cleaning after a guest leaves: vacant dirty
        rooms[roomIndex][3] = "VD"
    return ""


def checkIn(rooms, bookings):
    # Terminal version of check-in
    print("\n--- Check In ---")
    searchText = input("Guest name or room number: ")

    # Only reservations that have not checked in yet
    waiting = []
    for i in findBookings(bookings, searchText):
        if bookings[i][5] == "no":
            waiting.append(i)

    if len(waiting) == 0:
        print("No reservations waiting to check in match that search.")
        return

    index = chooseBooking(bookings, waiting)
    if index == -1:
        return

    error = checkInGuest(rooms, bookings, index, getToday())
    if error != "":
        print("Could not check in: " + error)
    else:
        print(bookings[index][0] + " is checked in to room " + bookings[index][2] + ".")


def checkOut(rooms, bookings):
    # Terminal version of check-out, prints the final bill
    print("\n--- Check Out ---")
    searchText = input("Guest name or room number: ")

    # Only guests who are in the hotel now
    staying = []
    for i in findBookings(bookings, searchText):
        if bookings[i][5] == "yes":
            staying.append(i)

    if len(staying) == 0:
        print("No checked-in guests match that search.")
        return

    index = chooseBooking(bookings, staying)
    if index == -1:
        return

    # Work out the bill while the room still counts as occupied
    bill = getBookingBill(rooms, bookings, index)
    charges = getBookingCharges(rooms, bookings, index)
    error = checkOutGuest(rooms, bookings, index)
    if error != "":
        print("Could not check out: " + error)
        return

    booking = bookings[index]
    print("\nInvoice " + getConfirmationNumber(bookings, index))
    print("Guest: " + booking[0] + ", room " + booking[2])
    print("Stay:  " + booking[3] + " to " + booking[4])
    printCharges(charges)
    printQuote(bill)
    print("Room " + booking[2] + " is now VD (vacant dirty) for housekeeping.")


# ---------------------------------------------------------------
# Room status
# ---------------------------------------------------------------

def setRoomStatus(rooms, roomNum, newStatus):
    # Changes a room's status code. Returns "" if it worked, or an error message.
    roomNum = roomNum.strip()
    newStatus = newStatus.strip().upper()
    roomIndex = findRoom(rooms, roomNum)
    if roomIndex == -1:
        return "Room " + roomNum + " doesn't exist."
    if newStatus not in STATUS_CODES:
        return "Status must be one of: " + ", ".join(STATUS_CODES) + "."
    rooms[roomIndex][3] = newStatus
    return ""


def getAllowedStatuses(bookings, roomNum):
    # The codes that make sense for a room right now.
    # A room with a checked-in guest can only be OC or OD.
    # An empty room can be VC, VD, INS, or OOO (OC/OD come from check-in).
    if getGuestInRoom(bookings, roomNum) != -1:
        return ["OC", "OD"]
    else:
        return ["VC", "VD", "INS", "OOO"]


def changeRoomStatus(rooms, bookings, roomNum, newStatus):
    # Like setRoomStatus, but also checks the code fits the room's guest.
    # Returns "" if it worked, or an error message.
    newStatus = newStatus.strip().upper()
    if newStatus not in getAllowedStatuses(bookings, roomNum):
        if getGuestInRoom(bookings, roomNum) != -1:
            return "Room " + roomNum + " has a guest checked in, so it can only be OC or OD."
        return "Room " + roomNum + " is empty. OC and OD are set by checking a guest in."
    return setRoomStatus(rooms, roomNum, newStatus)


def getGuestInRoom(bookings, roomNum):
    # Returns the position of the guest staying in this room now, or -1
    for i in range(len(bookings)):
        if bookings[i][2] == roomNum and bookings[i][5] == "yes":
            return i
    return -1


def showRooms(rooms):
    # Prints every room with its status code
    print("\n--- All Rooms ---")
    print("  Room  Type     Rate       Status")
    for room in rooms:
        print("  " + room[0].ljust(5) + " " + room[1].ljust(8) + " " + money(room[2]).ljust(10) + " "
              + room[3].ljust(4) + " " + describeRoomStatus(room[3]))


def showOccupancy(rooms, bookings):
    # Prints tonight's occupancy, the same number the Night Audit shows
    today = getToday()
    print("Occupancy tonight: " + str(calculateOccupancy(rooms, bookings, today)) + "% ("
          + str(len(getTonightStays(rooms, bookings, today))) + " of "
          + str(countSellableRooms(rooms)) + " sellable rooms)")


def updateStatus(rooms):
    # Terminal version: change a room to clean, dirty, or occupied
    print("\n--- Update Room Status ---")
    showRooms(rooms)
    print("\nStatus codes:")
    for i in range(len(STATUS_CODES)):
        print("  " + STATUS_CODES[i].ljust(4) + " " + STATUS_NAMES[i])
    roomNum = input("\nRoom number: ").strip()
    newStatus = input("New status code: ").strip().upper()
    error = setRoomStatus(rooms, roomNum, newStatus)
    if error != "":
        print("Not updated: " + error)
    else:
        print("Room " + roomNum + " is now " + newStatus + " (" + describeRoomStatus(newStatus) + ").")


# ---------------------------------------------------------------
# Daily report
# ---------------------------------------------------------------

def getArrivals(bookings, today):
    # Positions of guests due to arrive today who have not checked in yet
    arrivals = []
    for i in range(len(bookings)):
        if bookings[i][3] == today and bookings[i][5] == "no":
            arrivals.append(i)
    return arrivals


def getDepartures(bookings, today):
    # Positions of guests due to leave today who have not checked out yet
    departures = []
    for i in range(len(bookings)):
        if bookings[i][4] == today and bookings[i][5] == "yes":
            departures.append(i)
    return departures


def getInHouse(bookings):
    # Positions of every guest staying at the hotel right now
    inHouse = []
    for i in range(len(bookings)):
        if bookings[i][5] == "yes":
            inHouse.append(i)
    return inHouse


def getRoomsByStatus(rooms, status):
    # Returns a list of rooms that have this status
    matches = []
    for room in rooms:
        if room[3] == status:
            matches.append(room)
    return matches


def calculateRevenue(rooms, bookings):
    # Room revenue (before tax) from guests staying now plus finished stays
    revenue = 0
    for i in range(len(bookings)):
        if bookings[i][5] == "yes" or bookings[i][5] == "out":
            bill = getBookingBill(rooms, bookings, i)
            revenue = revenue + bill[5]
    return round(revenue, 2)


def projectOccupancy(rooms, bookings, startDate, days):
    # Returns a list with the booked occupancy % for each night, starting at startDate.
    # Each night uses calculateOccupancy, the same rule as tonight's number.
    percents = []
    for night in getNextDays(startDate, days):
        percents.append(calculateOccupancy(rooms, bookings, night))
    return percents


def projectRevenue(rooms, bookings, startDate, days):
    # Returns a list with the room revenue (before tax) booked for each night.
    # Each night uses calculateRoomRevenue, the same rule as tonight's number.
    totals = []
    for night in getNextDays(startDate, days):
        totals.append(calculateRoomRevenue(rooms, bookings, night))
    return totals


def countRoomsByStatus(rooms):
    # Returns a list of counts that lines up with STATUS_CODES,
    # like [5, 2, 1, 1, 2, 1] for VC, VD, OC, OD, INS, OOO
    counts = []
    for code in STATUS_CODES:
        counts.append(len(getRoomsByStatus(rooms, code)))
    return counts


def dailyReport(rooms, bookings):
    # Terminal version of the night audit: the end-of-day summary for the front desk
    today = getToday()
    arrivals = getArrivals(bookings, today)
    departures = getDepartures(bookings, today)
    inHouse = getInHouse(bookings)
    toClean = getRoomsToClean(rooms)
    statusCounts = countRoomsByStatus(rooms)

    print("\n========== Night Audit: " + today + " ==========")
    print("Occupancy:      " + str(calculateOccupancy(rooms, bookings, today)) + "% ("
          + str(len(getTonightStays(rooms, bookings, today))) + " of "
          + str(countSellableRooms(rooms)) + " sellable rooms tonight)")
    print("Room revenue:   " + money(calculateRoomRevenue(rooms, bookings, today)) + " (before tax)")
    print("ADR:            " + money(calculateADR(rooms, bookings, today)))
    print("RevPAR:         " + money(calculateRevPAR(rooms, bookings, today)))
    print("Rooms ready:    " + str(len(getReadyRooms(rooms))) + " (VC + INS)")
    print("Revenue from current and finished stays: " + money(calculateRevenue(rooms, bookings)) + " (before tax)")

    print("\nRoom status:")
    for i in range(len(STATUS_CODES)):
        print("  " + STATUS_CODES[i].ljust(4) + " " + STATUS_NAMES[i].ljust(15) + " " + str(statusCounts[i]))

    print("\nArrivals (" + str(len(arrivals)) + "):")
    if len(arrivals) == 0:
        print("  None")
    for i in arrivals:
        print("  " + getConfirmationNumber(bookings, i) + "  " + bookings[i][0] + " - room " + bookings[i][2])

    print("\nDepartures (" + str(len(departures)) + "):")
    if len(departures) == 0:
        print("  None")
    for i in departures:
        print("  " + getConfirmationNumber(bookings, i) + "  " + bookings[i][0] + " - room " + bookings[i][2])

    print("\nIn-House (" + str(len(inHouse)) + "):")
    if len(inHouse) == 0:
        print("  None")
    for i in inHouse:
        print("  " + getConfirmationNumber(bookings, i) + "  " + bookings[i][0] + " - room "
              + bookings[i][2] + " until " + bookings[i][4])

    print("\nHousekeeping (" + str(len(toClean)) + " to clean):")
    if len(toClean) == 0:
        print("  None")
    for room in toClean:
        print("  Room " + room[0] + " (" + room[1] + ") " + room[3])
    print("==============================================")
