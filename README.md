This Assessment given by everdrive on 5 dec 2026
# Last Seat – Technical Assessment

This repository contains my implementation of the Last Seat technical assessment.

The assessment is divided into four parts, covering:
- Part 1: Request Validation
- Part 2: Seat Reservation and Hold Processing
- Part 3: Party Seating and Waiting Queue Management
- Part 4: Group Booking Optimization


Assessment overview:
lastseat/
├── example/
│   ├── input/
│   ├── expected_output/
│   └── my_output/
├── src/
│   ├── part1.py
│   ├── part2.py
│   ├── part3.py
│   ├── part4.py
│   └── test_part1.py
└── README.md


**we will consider those outputs which are match with expected outputs given by them**
How to Run the Project

Open a terminal in the project root directory.

Part 1 – Request Validation

Validates reservation requests and identifies invalid requests.

python src/part1.py --data ./example/input --out ./example/my_output

Output:
example/my_output/part1_checks.csv

Part 2 – Seat Reservation Processing

Processes HOLD, CONFIRM and CANCEL requests. It also handles seat availability and expiration of temporary holds.

python src/part2.py --data ./example/input --out ./example/my_output

Output:
example/my_output/part2_results.csv

Part 3 – Party Seating and Waiting Queue

Assigns adjacent seats to parties, manages waiting parties and assigns newly available seats when other parties leave.

python src/part3.py --data ./example/input --out ./example/my_output

Output:
example/my_output/part3_seating.csv

Part 4 – Group Booking Optimization

Finds a valid seating plan for group bookings while maximizing the total number of seats sold.

python src/part4.py --data ./example/input --out ./example/my_output

Output:
example/my_output/part4_plan.csv

Testing and Validation

The generated output files can be compared with the provided expected output files.

For example, in PowerShell:

Compare-Object `
  (Import-Csv ./example/expected_output/part1_checks.csv) `
  (Import-Csv ./example/my_output/part1_checks.csv) `
  -Property request_id,check

For Part 2:

Compare-Object `
  (Import-Csv ./example/expected_output/part2_results.csv) `
  (Import-Csv ./example/my_output/part2_results.csv) `
  -Property request_id,result

No differences indicate that the compared output files match.

For Part 4, different valid seating arrangements may be possible. The important checks are that no seats overlap and the total number of seats sold is maximized.
