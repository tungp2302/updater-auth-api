from __future__ import annotations

from main import _format_validation_row


class FakeRow(dict):
    def __getitem__(self, key):
        return dict.__getitem__(self, key)


row = FakeRow(
    {
        "allowed": True,
        "reason_code": None,
        "message": "launch authorized",
        "account_id": None,
        "active_device_count": 2,
        "max_devices": 4,
    }
)

result = _format_validation_row(row)
assert result["allowed"] is True
assert result["active_device_count"] == 2
assert result["max_devices"] == 4
print("smoke_test passed")
