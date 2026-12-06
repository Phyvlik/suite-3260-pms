# CIS 3260 Group 12
# Vivek Patel and Michelle Chavez
#
# FileManager.py
# Reads the hotel's data from text files into 2D lists, and writes the
# lists back to the files when we are done.
#
# rooms.txt    -> one room per line:    number,type,rate,status
#                 status is a code: VC, VD, OC, OD, INS, or OOO
# bookings.txt -> one booking per line: name,phone,room,checkIn,checkOut,checkedIn
#
# In the program:
#   each room is a list    [number, type, rate, status]       (rate is a float)
#   each booking is a list [name, phone, room, checkIn, checkOut, checkedIn]
#   checkedIn is "no" (reserved), "yes" (staying now), or "out" (stay finished)


def loadRooms(filename):
    # Read every room from the file and return them as a 2D list
    rooms = []

    # Extra skill: outside class - try/except so a missing file does not crash the program
    try:
        file = open(filename, "r", encoding="utf-8")
        for line in file:
            line = line.strip()
            # Skip blank lines
            if line != "":
                parts = line.split(",")
                # A good line has exactly 4 parts
                if len(parts) == 4:
                    number = parts[0].strip()
                    roomType = parts[1].strip()
                    status = parts[3].strip().upper()
                    # Older files used words instead of codes, so convert them
                    if status == "CLEAN":
                        status = "VC"
                    elif status == "DIRTY":
                        status = "VD"
                    elif status == "OCCUPIED":
                        status = "OC"
                    # Extra skill: outside class - try/except to skip a rate that is not a number
                    try:
                        rate = float(parts[2])
                        rooms.append([number, roomType, rate, status])
                    except ValueError:
                        pass
        file.close()
    except FileNotFoundError:
        # No file yet, so we start with an empty list
        rooms = []

    return rooms


def loadBookings(filename):
    # Read every booking from the file and return them as a 2D list
    bookings = []

    # Extra skill: outside class - try/except so a missing file does not crash the program
    try:
        file = open(filename, "r", encoding="utf-8")
        for line in file:
            line = line.strip()
            if line != "":
                parts = line.split(",")
                # A good line has exactly 6 parts
                if len(parts) == 6:
                    name = parts[0].strip()
                    phone = parts[1].strip()
                    room = parts[2].strip()
                    checkIn = parts[3].strip()
                    checkOut = parts[4].strip()
                    checkedIn = parts[5].strip().lower()
                    bookings.append([name, phone, room, checkIn, checkOut, checkedIn])
        file.close()
    except FileNotFoundError:
        bookings = []

    return bookings


def saveRooms(filename, rooms):
    # Write every room back to the file, one per line
    file = open(filename, "w", encoding="utf-8")
    for room in rooms:
        # format(..., ".2f") always writes the rate with 2 decimal places
        line = room[0] + "," + room[1] + "," + format(room[2], ".2f") + "," + room[3]
        file.write(line + "\n")
    file.close()


def saveBookings(filename, bookings):
    # Write every booking back to the file, one per line
    file = open(filename, "w", encoding="utf-8")
    for booking in bookings:
        line = booking[0] + "," + booking[1] + "," + booking[2] + "," + booking[3] + "," + booking[4] + "," + booking[5]
        file.write(line + "\n")
    file.close()
