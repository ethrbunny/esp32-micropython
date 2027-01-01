

import machine
import ujson


def load_board():
    hardware_id = machine.unique_id().hex()

    print("Hardware ID:", hardware_id)

    with open("/lib/boards/boards.json", "r") as f:
        board_map = ujson.load(f)

    board_name = board_map.get(hardware_id)

    if board_name is None:
        raise RuntimeError(
            "Unknown board hardware ID: " + hardware_id
        )

    module_name = board_name.replace("-", "_")

    module = __import__(
        "boards." + module_name,
        None,
        None,
        ("BOARD",)
    )

    board = module.BOARD
    print("Board identified:", board["name"])

    return board
