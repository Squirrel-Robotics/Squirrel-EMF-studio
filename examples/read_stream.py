"""Read receiver positions or skeletons from a running EMF terminal session."""
import argparse

from emf_hand_sdk import EMFClient, EMFStreamError, RECEIVERS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emf", help="Path to the EMF CLI launcher")
    parser.add_argument("--hand", choices=("left", "right", "both"), default="left")
    parser.add_argument("--type", choices=("sensors", "skeleton"), default="sensors")
    args = parser.parse_args()
    client = EMFClient(args.emf)
    try:
        if args.type == "sensors":
            with client.sensors(args.hand) as stream:
                for frame in stream:
                    if frame.fresh:
                        points = {channel: frame.relative_position(channel, unit="mm") for channel in RECEIVERS}
                        print(frame.side, frame.host_ns, points)
        else:
            with client.skeletons(args.hand) as stream:
                for frame in stream:
                    if frame.valid:
                        print(frame.side, frame.status, frame.position("index_tip", unit="mm"))
    except KeyboardInterrupt:
        pass
    except EMFStreamError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
