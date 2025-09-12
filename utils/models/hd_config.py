from dataclasses import dataclass, fields, asdict
from typing import Any, Dict


@dataclass
class HdConfig:
    use_dll_hd: bool
    aan_saturation_ratio: float
    aan_depth_hd: int
    aan_depth_hd_plus: int
    enable_hd_logs: bool
    aan_per_pocket_min: int = 1
    aan_std_pocket_min: int = 1
    min_percent_of_pockets_used: float = 0.2
    direct_sort_pallet_helper_scheduled_percentage: float = 0.0
    direct_sort_pallet_helper_unscheduled_percentage: float = 0.0
    scf_pallet_helper_scheduled_percentage: float = 0.0
    scf_pallet_helper_unscheduled_percentage: float = 0.0
    direct_sort_pallet_helper_scheduled_beyond_capacity: float = 0.0
    direct_sort_pallet_helper_unscheduled_beyond_capacity: float = 0.0
    scf_pallet_helper_scheduled_beyond_capacity: float = 0.0
    scf_pallet_helper_unscheduled_beyond_capacity: float = 0.0
    scheduled_min_std: int = 0
    scheduled_min_per: int = 0
    unscheduled_min_per: int = 0
    unscheduled_min_std: int = 0
    max_pieces: int = 0
    include_origin_hd: bool = True

    @classmethod
    def from_configuration(cls, configuration: Dict[str, Any]) -> "HdConfig":
        hd_cfg = configuration["postal_configuration"]["hd_configuration"]

        valid_keys = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in hd_cfg.items() if k in valid_keys}

        return cls(**filtered)

    def as_dict(self) -> dict:
        return asdict(self)
