#!/usr/bin/env bash
# Reproduces every number in the README table.
# Usage: bash run_all.sh
set -euo pipefail

gcc -O3 -march=native -o sim sim.c -lm
echo "built."

# args: episodes paths beta beta_fork warm horizon cancel_at seed reps
echo "main run, seed 12345 ..."
./sim 2000 64 1.0 -1  1500 250 50 12345 32 > het.csv
echo "replication, seed 777 ..."
./sim 2000 64 1.0 -1  1500 250 50 777   32 > het2.csv
echo "monotonicity: fork assumes non-reactive counterparties ..."
./sim 2000 64 1.0 0.0 1500 250 50 12345 32 > mis_0.0.csv
echo "monotonicity: fork over-reacts ..."
./sim 2000 64 1.0 2.5 1500 250 50 12345 32 > mis_2.5.csv

for f in het het2 mis_0.0 mis_2.5; do
  echo
  echo "================ $f ================"
  python3 analyse.py "$f.csv"
done
