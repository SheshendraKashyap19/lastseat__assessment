
import csv
import re
import argparse
from pathlib import Path

# Coaches are ordered alphabetically, excluding I.
COACH_ORDER = "ABCDEFGHJK"

VALID_ACTIONS = {"HOLD", "CONFIRM", "CANCEL"}
MAX_HOLD_SIZE = 6

# Valid seat examples: A1, B10, J12
SEAT_PATTERN = re.compile(r"^([A-HJ-K])([1-9][0-9]*)$")


def load_trains(trains_file):
    """Read train details from trains.csv."""
    trains = {}

    with open(
        trains_file, "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            train_id = row["train_id"]

            trains[train_id] = {
                "coaches": int(row["coaches"]),
                "seats_per_coach": int(row["seats_per_coach"])
            }

    return trains


def is_valid_seat(seat, train):
    """Check whether a seat exists on the specified train."""
    match = SEAT_PATTERN.fullmatch(seat)

    if match is None:
        return False

    coach = match.group(1)
    seat_number = int(match.group(2))

    available_coaches = COACH_ORDER[:train["coaches"]]

    if coach not in available_coaches:
        return False

    if seat_number > train["seats_per_coach"]:
        return False

    return True


def validate_request(request, trains):
    """Validate one request using the required check precedence."""

    action = request["action"]
    user_id = request["user_id"]
    train_id = request["train_id"]
    seats = request["seats"]
    ref_request_id = request["ref_request_id"]

    # 1. Check action.
    if action not in VALID_ACTIONS:
        return "BAD_ACTION"

    # 2. Check required fields.
    if not user_id or not train_id:
        return "MISSING_FIELD"

    if action == "HOLD" and not seats:
        return "MISSING_FIELD"

    if action in {"CONFIRM", "CANCEL"} and not ref_request_id:
        return "MISSING_FIELD"

    # 3. Check train.
    if train_id not in trains:
        return "UNKNOWN_TRAIN"

    # 4 and 5. Check HOLD quantity and seats.
    if action == "HOLD":
        requested_seats = seats.split("|")

        if len(requested_seats) > MAX_HOLD_SIZE:
            return "BAD_QUANTITY"

        non_empty_seats = [
            seat for seat in requested_seats if seat
        ]

        if len(non_empty_seats) != len(set(non_empty_seats)):
            return "BAD_QUANTITY"

        for seat in requested_seats:
            if not is_valid_seat(seat, trains[train_id]):
                return "BAD_SEAT"

    # 6. Request is valid.
    return "OK"


def process_requests(requests_file, trains):
    """Process requests in file order, ignoring repeated request IDs."""

    results = []
    seen_request_ids = set()

    with open(
        requests_file, "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        for request in reader:
            request_id = request["request_id"]

            # Only the first occurrence counts.
            if request_id in seen_request_ids:
                continue

            seen_request_ids.add(request_id)

            check = validate_request(request, trains)

            results.append({
                "request_id": request_id,
                "check": check
            })

    return results


def write_results(results, output_file):
    """Write validation results to part1_checks.csv."""

    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(
        output_file, "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["request_id", "check"]
        )

        writer.writeheader()
        writer.writerows(results)


def run(data_dir, output_dir):
    """Run the complete Part 1 process."""

    data_dir = Path(data_dir)
    output_dir = Path(output_dir)

    trains = load_trains(data_dir / "trains.csv")

    results = process_requests(
        data_dir / "requests.csv",
        trains
    )

    output_file = output_dir / "part1_checks.csv"

    write_results(results, output_file)

    print("Part 1 completed successfully.")
    print(f"Distinct requests processed: {len(results)}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Last Seat - Part 1"
    )

    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)

    args = parser.parse_args()

    run(args.data, args.out)
