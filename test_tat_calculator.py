import pandas as pd
from datetime import datetime
from tat_calculator import TATCalculator
import json

def main():
    # Load data
    df = pd.read_excel('ts_small.xlsx')
    print(f"\nLoaded {len(df)} POs from ts_small.xlsx")
    
    # Initialize calculator
    calculator = TATCalculator('stages_config.json')
    
    # Test with a specific PO
    test_po = 'PO374147PROB-0001921'
    print(f"\nTesting with PO: {test_po}")
    
    # Get the PO row
    po_row = df[df['po_razin_id'] == test_po].iloc[0]
    
    # Calculate TAT
    results = calculator.calculate_tat(po_row)
    
    # Prepare output data
    output_data = {
        "po_id": test_po,
        "stages": {}
    }
    
    # Print results and prepare output
    print("\nTAT Calculation Results:")
    print("=" * 80)
    
    for stage_num, result in results.items():
        stage_config = calculator.stages_config.stages[stage_num]
        print(f"\nStage {stage_num} ({result['name']}):")
        print(f"Process Flow: {stage_config.process_flow.process_type}")
        print(f"Team Owner: {stage_config.process_flow.team_owner}")
        print(f"Critical Path: {stage_config.process_flow.critical_path}")
        print(f"Lead Time: {stage_config.lead_time} days" if stage_config.lead_time else "No lead time")
        print(f"Timestamp: {result['timestamp']}")
        print(f"Formula: {result['formula']}")
        print("-" * 80)
        
        # Add to output data
        output_data["stages"][stage_num] = {
            "name": result['name'],
            "process_flow": {
                "process_type": stage_config.process_flow.process_type,
                "team_owner": stage_config.process_flow.team_owner,
                "critical_path": stage_config.process_flow.critical_path,
                "handoff_points": stage_config.process_flow.handoff_points,
                "parallel_processes": stage_config.process_flow.parallel_processes
            },
            "lead_time": stage_config.lead_time,
            "timestamp": result['timestamp'].isoformat() if result['timestamp'] else None,
            "formula": result['formula']
        }
    
    # Save to JSON file
    output_file = f"calculated_ts_{test_po}.json"
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)
    print(f"\nResults saved to {output_file}")

if __name__ == "__main__":
    main() 