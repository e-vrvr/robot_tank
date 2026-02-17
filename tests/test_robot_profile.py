from robot_brain.robot_profile import get_robot_profile


def test_get_robot_profile_known_profile() -> None:
    profile = get_robot_profile("freenove_tank_default")
    assert profile.profile_id == "freenove_tank_default"
    assert profile.max_distance_cm == 150
    assert profile.max_speed == 0.7


def test_get_robot_profile_unknown_falls_back_to_default() -> None:
    profile = get_robot_profile("unknown_profile")
    assert profile.profile_id == "default"
