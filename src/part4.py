
import csv
import argparse
from pathlib import Path

COACH_ORDER = "ABCDEFGHJK"


def load_trains(filename):
    """Load train capacities."""
    trains = {}

    with open(filename, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            train_id = row["train_id"]
            coach_count = int(row["coaches"])
            seats_per_coach = int(row["seats_per_coach"])

            if coach_count > len(COACH_ORDER):
                raise ValueError(
                    f"Too many coaches for train {train_id}"
                )

            trains[train_id] = {
                "coach_count": coach_count,
                "seats_per_coach": seats_per_coach
            }

    return trains


def load_groups(filename, trains):
    """Load groups and validate their train and size."""
    groups = []

    with open(filename, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            group = {
                "group_id": row["group_id"],
                "train_id": row["train_id"],
                "arrival_order": int(row["arrival_order"]),
                "size": int(row["size"])
            }

            if group["train_id"] not in trains:
                raise ValueError(
                    f"Unknown train: {group['train_id']}"
                )

            if group["size"] <= 0:
                raise ValueError(
                    f"Invalid group size: {group['group_id']}"
                )

            groups.append(group)

    group_ids = [group["group_id"] for group in groups]

    if len(group_ids) != len(set(group_ids)):
        raise ValueError("Duplicate group_id found")

    return groups


def optimize_train(groups, coach_count, seats_per_coach):
    """
    Find the maximum number of seats that can be sold.

    Dynamic programming state:
        (seats used in coach A,
         seats used in coach B,
         seats used in coach C,
         seats used in coach D)

    For each group, either:
        - Skip the group.
        - Place the complete group in one coach.

    Each state stores one valid placement plan.
    """

    initial_state = tuple([0] * coach_count)

    # State -> list of accepted placements.
    # Each placement is (group_id, coach_index, first_seat).
    dp = {
        initial_state: []
    }

    groups = sorted(
        groups,
        key=lambda group: group["arrival_order"]
    )

    for group in groups:
        group_size = group["size"]
        group_id = group["group_id"]

        # Copy existing states: this represents rejecting the group.
        next_dp = dict(dp)

        # Try accepting the group in each coach.
        for used_seats, placements in dp.items():

            for coach_index in range(coach_count):
                new_used = (
                    used_seats[coach_index] + group_size
                )

                if new_used > seats_per_coach:
                    continue

                new_state = list(used_seats)
                new_state[coach_index] = new_used
                new_state = tuple(new_state)

                # Groups are placed consecutively in each coach.
                first_seat = used_seats[coach_index] + 1

                if new_state not in next_dp:
                    next_dp[new_state] = placements + [
                        (
                            group_id,
                            coach_index,
                            first_seat
                        )
                    ]

        dp = next_dp

    # The total seats sold equals the sum of occupied seats.
    best_state = max(
        dp,
        key=lambda state: sum(state)
    )

    best_plan = dp[best_state]
    seats_sold = sum(best_state)

    return best_plan, seats_sold


def create_plan(groups, trains):
    """Optimize each train independently."""
    groups_by_train = {
        train_id: []
        for train_id in trains
    }

    for group in groups:
        groups_by_train[group["train_id"]].append(group)

    results = []

    for train_id, train in trains.items():
        train_groups = groups_by_train[train_id]

        placements, seats_sold = optimize_train(
            train_groups,
            train["coach_count"],
            train["seats_per_coach"]
        )

        for group_id, coach_index, first_seat in placements:
            results.append({
                "group_id": group_id,
                "train_id": train_id,
                "coach": COACH_ORDER[coach_index],
                "first_seat": first_seat
            })

        print(
            f"{train_id}: {seats_sold} seats sold "
            f"out of "
            f"{train['coach_count'] * train['seats_per_coach']}"
        )

    # Keep output in train, coach and seat order.
    coach_positions = {
        coach: index
        for index, coach in enumerate(COACH_ORDER)
    }

    train_positions = {
        train_id: index
        for index, train_id in enumerate(trains)
    }

    results.sort(
        key=lambda row: (
            train_positions[row["train_id"]],
            coach_positions[row["coach"]],
            row["first_seat"]
        )
    )

    return results


def write_results(results, output_file):
    """Write the final seating plan."""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "group_id",
                "train_id",
                "coach",
                "first_seat"
            ]
        )

        writer.writeheader()
        writer.writerows(results)


def validate_plan(results, groups, trains):
    """Check that the output has no overlapping or impossible placements."""
    group_sizes = {
        group["group_id"]: group["size"]
        for group in groups
    }

    occupied = {
        train_id: {
            coach: set()
            for coach in COACH_ORDER[:train["coach_count"]]
        }
        for train_id, train in trains.items()
    }

    for row in results:
        group_id = row["group_id"]
        train_id = row["train_id"]
        coach = row["coach"]
        first_seat = row["first_seat"]
        size = group_sizes[group_id]

        if coach not in occupied[train_id]:
            raise ValueError(
                f"Invalid coach for group {group_id}"
            )

        last_seat = first_seat + size - 1

        if first_seat < 1:
            raise ValueError(
                f"Invalid first seat for group {group_id}"
            )

        if last_seat > trains[train_id]["seats_per_coach"]:
            raise ValueError(
                f"Group {group_id} exceeds coach capacity"
            )

        for seat_number in range(first_seat, last_seat + 1):
            if seat_number in occupied[train_id][coach]:
                raise ValueError(
                    f"Seat overlap: {train_id} {coach}{seat_number}"
                )

            occupied[train_id][coach].add(seat_number)

    print("Plan validation passed: no overlaps or impossible placements.")


def run(data_dir, output_dir):
    data_dir = Path(data_dir)
    output_dir = Path(output_dir)

    trains = load_trains(data_dir / "trains.csv")

    groups = load_groups(
        data_dir / "group_bookings.csv",
        trains
    )

    results = create_plan(groups, trains)

    validate_plan(results, groups, trains)

    output_file = output_dir / "part4_plan.csv"
    write_results(results, output_file)

    total_seats = sum(
        group["size"]
        for group in groups
        if group["group_id"] in {
            row["group_id"] for row in results
        }
    )

    print(f"Groups considered: {len(groups)}")
    print(f"Groups accepted: {len(results)}")
    print(f"Total seats sold: {total_seats}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Last Seat - Part 4"
    )

    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)

    args = parser.parse_args()
    run(args.data, args.out)
