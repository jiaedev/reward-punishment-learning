"""Check one EEGLAB recording with bounded sample reads and no preprocessing."""

import argparse
import json
from pathlib import Path
import sys

import mne
import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--eeg-file",
        required=True,
        help="Path to one .set file, relative to the configured data_root.",
    )
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parent.parent

    try:
        with (project_root / "config.local.json").open(encoding="utf-8") as stream:
            config = json.load(stream)
        if not isinstance(config, dict):
            raise ValueError("config.local.json must contain a JSON object.")
        data_root = config.get("data_root")
        if not isinstance(data_root, str) or not data_root.strip():
            raise ValueError("'data_root' must be a non-empty string.")
        data_path = Path(data_root)
        if not data_path.is_absolute():
            data_path = project_root / data_path
        data_path = data_path.resolve()
        if not data_path.is_dir():
            raise ValueError(f"Data directory does not exist: {data_path}")

        relative_path = Path(args.eeg_file)
        if relative_path.is_absolute():
            raise ValueError("--eeg-file must be relative to data_root.")
        eeg_path = (data_path / relative_path).resolve()
        if not eeg_path.is_relative_to(data_path):
            raise ValueError("--eeg-file must stay inside data_root.")
        if eeg_path.suffix.lower() != ".set" or not eeg_path.is_file():
            raise ValueError("--eeg-file must identify an existing EEGLAB .set file.")

        print(f"Recording: {eeg_path.relative_to(data_path)}")
        print(f"MNE version: {mne.__version__}")
        # Preserve reader defaults for channel types and imported positions.
        # Their scientific validity must be checked in later research stages.
        raw = mne.io.read_raw_eeglab(eeg_path, preload=False, verbose="WARNING")
        try:
            if raw.preload:
                raise RuntimeError("This minimal check requires a recording that supports lazy loading.")
            sfreq = float(raw.info["sfreq"])
            n_channels = len(raw.ch_names)
            if not np.isfinite(sfreq) or sfreq <= 0 or raw.n_times <= 0 or n_channels == 0:
                raise ValueError("Recording dimensions or sampling frequency are invalid.")

            print(f"Preloaded: {raw.preload}")
            print(f"Channels: {n_channels}")
            print(f"Channel names: {', '.join(raw.ch_names)}")
            print(f"Sampling frequency (Hz): {sfreq:g}")
            print(f"Samples per channel: {raw.n_times}")
            print(f"Duration (n_times / sfreq, seconds): {raw.n_times / sfreq:.6f}")
            print(f"Imported annotations: {len(raw.annotations)} (meaning not validated)")

            # Read at most one second at the beginning, middle, and end.
            window = min(max(1, round(sfreq)), raw.n_times)
            starts = sorted({0, (raw.n_times - window) // 2, raw.n_times - window})
            for start in starts:
                stop = start + window
                data = raw.get_data(start=start, stop=stop)
                if data.shape != (n_channels, window) or not np.isfinite(data).all():
                    raise ValueError(f"Invalid sample block at samples [{start}, {stop}).")
                print(f"Sample read [{start}, {stop}): shape={data.shape}, finite=OK")
        finally:
            raw.close()
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("OK: One recording opened and bounded sample reads passed.")
    print("This is not a full integrity check, preprocessing, or EEG quality assessment.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
