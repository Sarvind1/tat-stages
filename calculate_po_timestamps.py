#!/usr/bin/env python3
"""
Script to calculate adjusted timestamps for a specific PO using the TATCalculator class.
"""

import pandas as pd
from tat_calculator import TATCalculator
import json

def calculate_po_timestamps(po_id: str, df: pd.DataFrame, calculator: TATCalculator) -> None:
    """Calculate and save adjusted timestamps for a specific PO."""
    if po_id not in df['po_razin_id'].values:
        print(f"PO ID {po_id} not found in the dataset.")
        return

    po_row = df[df['po_razin_id'] == po_id].iloc[0]
    adjusted_timestamps, reasoning = calculator.calculate_all_adjusted_timestamps(po_row)

    # Use stage names as keys
    stage_names = {stage_id: calculator.stages_config['stages'][stage_id]['name'] for stage_id in adjusted_timestamps.keys()}
    adjusted_timestamps_named = {stage_names[stage_id]: str(ts) for stage_id, ts in adjusted_timestamps.items()}
    reasoning_named = {stage_names[stage_id]: reason for stage_id, reason in reasoning.items()}

    # Save timestamps and reasoning to a JSON file
    output = {
        'po_id': po_id,
        'adjusted_timestamps': adjusted_timestamps_named,
        'reasoning': reasoning_named
    }
    with open(f'calculated_ts_{po_id}.json', 'w') as f:
        json.dump(output, f, indent=4)

    print(f"Timestamps for PO ID {po_id} saved to calculated_ts_{po_id}.json")

if __name__ == "__main__":
    # Load data
    df = pd.read_excel('ts_small.xlsx')
    calculator = TATCalculator('stages_config.json')

    # Example PO ID
    po_id = "PO374147PROB-0001921"
    calculate_po_timestamps(po_id, df, calculator) 