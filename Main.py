# CIS 3260 Group 12
# Vivek Patel and Michelle Chavez
#
# Main.py
# The terminal version of the hotel front desk.
# It loads the data, shows a menu over and over, calls the matching
# function, and saves everything when the user quits.
#
# Run it from the project folder:  python Main.py

import FileManager
import HotelFunctions

# Where the data files are kept
ROOMS_FILE = "data/rooms.txt"
BOOKINGS_FILE = "data/bookings.txt"


def displayMenu():
    # Prints the list of choices
    print("\n==============================")
    print("    Suite 3260 Front Desk")
    print("==============================")
    print("1. View all rooms")
    print("2. Book a room")
    print("3. Check in a guest")
    print("4. Check out a guest")
    print("5. Search for a guest")
    print("6. Update room status (VC, VD, OC, OD, INS, OOO)")
    print("7. Night audit (daily report)")
    print("8. Save and quit")


def main():
    # Load the rooms and bookings from the text files into 2D lists
    rooms = FileManager.loadRooms(ROOMS_FILE)
    bookings = FileManager.loadBookings(BOOKINGS_FILE)

    if len(rooms) == 0:
        print("No rooms were loaded. Check that " + ROOMS_FILE + " exists.")
        return

    print("Loaded " + str(len(rooms)) + " rooms and " + str(len(bookings)) + " bookings.")

    choice = ""
    while choice != "8":
        displayMenu()
        choice = input("Choose an option (1-8): ").strip()

        if choice == "1":
            HotelFunctions.showRooms(rooms)
            HotelFunctions.showOccupancy(rooms, bookings)
        elif choice == "2":
            HotelFunctions.bookRoom(rooms, bookings)
        elif choice == "3":
            HotelFunctions.checkIn(rooms, bookings)
        elif choice == "4":
            HotelFunctions.checkOut(rooms, bookings)
        elif choice == "5":
            HotelFunctions.searchGuest(bookings)
        elif choice == "6":
            HotelFunctions.updateStatus(rooms)
        elif choice == "7":
            HotelFunctions.dailyReport(rooms, bookings)
        elif choice == "8":
            # Save everything before quitting
            FileManager.saveRooms(ROOMS_FILE, rooms)
            FileManager.saveBookings(BOOKINGS_FILE, bookings)
            print("All changes saved. Goodbye!")
        else:
            print("Please choose a number from 1 to 8.")


# Start the program
main()
