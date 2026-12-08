
import csv
import argparse
from pathlib import Path


HOLD_EXPIRY_SECONDS = 300


def load_part1_checks(checks_file):
    """Load Part 1 validation results."""
    checks = {}

    with open(
        checks_file, "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            checks[row["request_id"]] = row["check"]

    return checks


def load_requests(requests_file):
    """Read requests in their original file order."""
    with open(
        requests_file, "r", newline="", encoding="utf-8-sig"
    ) as file:
        return list(csv.DictReader(file))


def process_requests(requests, checks):
    """
    Process valid requests and manage holds, sold seats
    and cancellations.
    """

    holds = {}

    # Stores seats currently held or sold.
    # Key: (train_id, seat)
    occupied_seats = set()

    results = []
    seen_request_ids = set()

    for request in requests:
        request_id = request["request_id"]

        # Only the first occurrence of a request counts.
        if request_id in seen_request_ids:
            continue

        seen_request_ids.add(request_id)

        # Process only requests accepted by Part 1.
        if checks.get(request_id) != "OK":
            continue

        current_time = int(request["time_s"])

        # Expire every active hold that is 300 seconds old
        # or older, before processing this request.
        for hold in holds.values():
            if hold["status"] == "HELD":
                age = current_time - hold["time_s"]

                if age >= HOLD_EXPIRY_SECONDS:
                    hold["status"] = "EXPIRED"

                    for seat in hold["seats"]:
                        occupied_seats.discard(
                            (hold["train_id"], seat)
                        )

        action = request["action"]
        user_id = request["user_id"]
        train_id = request["train_id"]

        result = None

        # --------------------------------
        # HOLD
        # --------------------------------
        if action == "HOLD":

            requested_seats = request["seats"].split("|")

            seat_keys = [
                (train_id, seat)
                for seat in requested_seats
            ]

            # All seats must be available.
            if any(
                seat_key in occupied_seats
                for seat_key in seat_keys
            ):
                result = "SEAT_TAKEN"

            else:
                # Reserve all seats together.
                occupied_seats.update(seat_keys)

                holds[request_id] = {
                    "request_id": request_id,
                    "user_id": user_id,
                    "train_id": train_id,
                    "seats": requested_seats,
                    "time_s": current_time,
                    "status": "HELD"
                }

                result = "HELD"

        # --------------------------------
        # CONFIRM
        # --------------------------------
        elif action == "CONFIRM":

            ref_id = request["ref_request_id"]
            hold = holds.get(ref_id)

            if hold is None or hold["train_id"] != train_id:
                result = "NO_SUCH_HOLD"

            elif hold["user_id"] != user_id:
                result = "NOT_YOURS"

            elif hold["status"] == "HELD":
                hold["status"] = "SOLD"
                result = "SOLD"

            elif hold["status"] == "SOLD":
                result = "ALREADY_SOLD"

            elif hold["status"] == "EXPIRED":
                result = "EXPIRED"

            elif hold["status"] == "CANCELLED":
                result = "CANCELLED"

        # --------------------------------
        # CANCEL
        # --------------------------------
        elif action == "CANCEL":

            ref_id = request["ref_request_id"]
            hold = holds.get(ref_id)

            if hold is None or hold["train_id"] != train_id:
                result = "NO_SUCH_HOLD"

            elif hold["user_id"] != user_id:
                result = "NOT_YOURS"

            elif hold["status"] == "HELD":
                hold["status"] = "CANCELLED"

                for seat in hold["seats"]:
                    occupied_seats.discard((train_id, seat))

                result = "CANCELLED"

            elif hold["status"] == "SOLD":
                hold["status"] = "CANCELLED"

                for seat in hold["seats"]:
                    occupied_seats.discard((train_id, seat))

                result = "CANCELLED"

            elif hold["status"] == "EXPIRED":
                result = "EXPIRED"

            elif hold["status"] == "CANCELLED":
                result = "CANCELLED"

        results.append({
            "request_id": request_id,
            "result": result
        })

    return results


def write_results(results, output_file):
    """Write Part 2 results to CSV."""

    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(
        output_file, "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["request_id", "result"]
        )

        writer.writeheader()
        writer.writerows(results)


def run(data_dir, output_dir, checks_file=None):

    data_dir = Path(data_dir)
    output_dir = Path(output_dir)

    # By default, read Part 1 results from the output folder.
    if checks_file is None:
        checks_file = output_dir / "part1_checks.csv"

    checks = load_part1_checks(checks_file)

    requests = load_requests(data_dir / "requests.csv")

    results = process_requests(requests, checks)

    output_file = output_dir / "part2_results.csv"

    write_results(results, output_file)

    print("Part 2 completed successfully.")
    print(f"Valid requests processed: {len(results)}")
    print(f"Output: {output_file}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Last Seat - Part 2"
    )

    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--checks", default=None)

    args = parser.parse_args()

    run(args.data, args.out, args.checks)
