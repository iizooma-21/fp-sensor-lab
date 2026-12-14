"""Arrange freshly generated .npz files into the folder layout the research code expects.

`generate_dataset.py` writes every file into one folder (default `data/`). The audit and the
training pipeline (`research/phase0_audit`, `research/phase1_pipeline`) read the layout in which
the dataset was originally delivered:

    <Dataset>/FPI_Fringe_Dataset_part1_code_labels_ideal/fpi_dataset/data/{train,val,test}_ideal.npz, labels.csv
    <Dataset>/FPI_Fringe_Dataset_part2_noisy_val_test/fpi_dataset/data/{val,test}_noisy.npz
    <Dataset>/FPI_Fringe_Dataset_part3_noisy_train_a/fpi_dataset/data/train_noisy_part1.npz
    <Dataset>/FPI_Fringe_Dataset_part4_noisy_train_b/fpi_dataset/data/train_noisy_part2.npz

Usage:
    python arrange_for_pipeline.py --src data --dst ../Dataset            # copies
    python arrange_for_pipeline.py --src data --dst ../Dataset --link     # symlinks instead
Then pass --data ../Dataset to the audit and training scripts.
"""
import argparse
import os
import shutil

LAYOUT = {
    "FPI_Fringe_Dataset_part1_code_labels_ideal": ["train_ideal.npz", "val_ideal.npz", "test_ideal.npz",
                                                   "labels.csv", "config_used.json", "preview.png"],
    "FPI_Fringe_Dataset_part2_noisy_val_test": ["val_noisy.npz", "test_noisy.npz"],
    "FPI_Fringe_Dataset_part3_noisy_train_a": ["train_noisy_part1.npz"],
    "FPI_Fringe_Dataset_part4_noisy_train_b": ["train_noisy_part2.npz"],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data", help="folder written by generate_dataset.py")
    ap.add_argument("--dst", required=True, help="Dataset folder to create")
    ap.add_argument("--link", action="store_true", help="symlink instead of copying")
    a = ap.parse_args()
    for part, files in LAYOUT.items():
        d = os.path.join(a.dst, part, "fpi_dataset", "data")
        os.makedirs(d, exist_ok=True)
        for f in files:
            s = os.path.abspath(os.path.join(a.src, f))
            t = os.path.join(d, f)
            if not os.path.exists(s):
                print(f"missing, skipped: {s}")
                continue
            if os.path.lexists(t):
                os.remove(t)
            if a.link:
                os.symlink(s, t)
            else:
                shutil.copy2(s, t)
            print(f"{'linked' if a.link else 'copied'} {f} -> {d}")


if __name__ == "__main__":
    main()
