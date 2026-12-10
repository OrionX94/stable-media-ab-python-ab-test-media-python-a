from src.streaming_experiment import MediaAsset, build_delivery


class DeterministicClient:
    def flag_value(self, key: str, user_id: str) -> str:
        assert key == "media-player-profile"
        assert user_id == "creator-7"
        return "B"

    def user(self, user_id: str) -> dict[str, str]:
        return {"id": user_id}


def test_treatment_assignment_stays_with_creator_delivery() -> None:
    delivery = build_delivery(
        DeterministicClient(),
        "media-player-profile",
        "creator-7",
        MediaAsset("clip-123", "https://media.example.test/clip-123.mp4"),
    )

    assert delivery.user_id == "creator-7"
    assert delivery.variant == "treatment"
    assert delivery.job.profile == "high-bitrate"

