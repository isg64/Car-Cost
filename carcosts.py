import sys


MPGNATIONAL = 25.6
CPGNATIONAL = 3.19



def distance_assign():
    print("")
    while True:
        distance = input("Enter the number of miles that you need to drive: ")
        try:
            distance = float(distance)
            if distance > 0:
                break
            else:
                print("Input a positive number.")
        except ValueError:
            print("Invalid input, try again.")
    return distance

def cpg_assign():
    print("")
    while True:
        print("Press 0 if you're unsure. It will autofill to current local price.")
        cpg = input("Enter the current cost per gallon: ")
        try:
            cpg = float(cpg)
            if cpg == 0:
                cpg = CPGNATIONAL
                break
            elif cpg > 0:
                break
            else:
                print("Input a positive number.")
        except ValueError:
            print("Invalid input, try again.")
    return cpg

def mpg_assign():
    print("")
    while True:
        print("Press 0 if you're unsure. It will autofill to National Average.")
        mpg = input("Enter your car's miles per gallon: ")
        try:
            mpg = float(mpg)
            if mpg == 0:
                mpg = MPGNATIONAL
                break
            elif mpg > 0:
                break
            else:
                print("Input a positive number.")
        except ValueError:
            print("Invalid input, try again.")
    return mpg

def drive_cost(specs):
    gallons = specs[0] / specs[2]
    cost = gallons * specs[1]
    return cost

def miles_tank(specs):
    tank = float(input("Enter the amount of gallons of gas your car can hold: "))
    return tank*specs[2]

def miles_dollar(specs):
    return specs[2]/specs[1]

def money_mile(cpg,mpg):
    return cpg/mpg


def main():
    specs = [distance_assign(),cpg_assign(),mpg_assign()]
    # distance = distance_assign()
    # cpg = cpg_assign()
    # mpg = mpg_assign()
    while True:
        print("")
        option = input(f"""
        Distance: {specs[0]} miles
        Cost Per Gallon: ${specs[1]:.2f}
        MPG: {specs[2]}

        Input a number:
        1. Edit Distance
        2. Edit Cost per Gallon
        3. Edit Miles per Gallon
        4. Cost to drive
        5. Miles per Tank
        6. Miles per Dollar
        7. Money per Mile
        8. Exit

        q to Quit
        =>""").lower()
        if option == '1':
            specs[0] = distance_assign()
        elif option == '2':
            specs[1] = cpg_assign()
        elif option == '3':
            specs[2] = mpg_assign()
        elif option == '4':
            print("")
            print(f"The appoximate cost to drive this distance is:\n${drive_cost(specs):.2f}")
        elif option == '5':
            print("")
            print(f"The approximate distance you can drive on a full tank is:\n{miles_tank(specs):.1f} miles")
        elif option == '6':
            print("")
            print(f"For ever $1 spent on gas, you can drive approximatly {miles_dollar(specs):.1f} miles.")
        elif option == '7':
            print("")
            print(f"For every mile driven, it will cost you approximatly ${money_mile(specs[1],specs[2]):.2f}")
        elif option == '8' or option == 'q':
            sys.exit(0)
        else:
            print("Invalid option. Try again")



if __name__ == "__main__":
    main()