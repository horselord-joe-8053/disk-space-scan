"""APFS volume parsing. Written before the parser."""

from sampler.measure import parse_apfs_capacity

SAMPLE = """
+-- Container disk3
|   +-> Volume disk3s1
|   |   APFS Volume Disk (Role):   disk3s1 (System)
|   |   Mount Point:               /System/Volumes/Update/mnt1
|   |   Capacity Consumed:         13558980608 B (13.6 GB)
|   +-> Volume disk3s2
|   |   APFS Volume Disk (Role):   disk3s2 (Preboot)
|   |   Capacity Consumed:         11501957120 B (11.5 GB)
|   +-> Volume disk3s5
|       APFS Volume Disk (Role):   disk3s5 (Data)
|       Mount Point:               /System/Volumes/Data
|       Capacity Consumed:         100 B (100 B)
+-- Container disk7
    +-> Volume disk7s2
        APFS Volume Disk (Role):   disk7s2 (No specific role)
        Capacity Consumed:         999 B (999 B)
"""


def test_internal_system_and_preboot_only():
    found = parse_apfs_capacity(SAMPLE)
    assert found["apfs:system"] == 13558980608
    assert found["apfs:preboot"] == 11501957120
    assert "apfs:data" not in found
