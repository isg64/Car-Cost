import sys


MPGNATIONAL = 20
CPGNATIONAL = 3.19


distance = float(input("Enter the number of miles that you need to drive: "))

print("Press 0 if you're unsure. It will autofill to National Average")
cpg = float(input("Enter the current cost per gallon: "))
if cpg == 0:
    cpg = CPGNATIONAL

mpg = float(input("Enter your car's miles per gallon: "))
if mpg == 0:
    mpg = MPGNATIONAL


def main():
    option = (int(input(f"""Distance: {distance}
    Cost Per Gallon: {cpg}
    MPG: {mpg}

    Input a number:
    1. Edit Distance
    2. Edit Cost per Gallon
    3. Edit Miles per Gallon
    4. 
    5. 
    """)))
    if option == 1:
        -
    elif option == 2:
        -
    elif option == 3:
        -
    elif option == 4:
        -
    elif option == 5:
        -
    else:
        print("Invalid input. Try again")
        main()



if __name__ == "__main__":
    main()