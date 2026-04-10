#!/usr/bin/env python3
"""
TAT Calculator Usage Example
Shows how to use the TAT calculator with your Excel file
"""

import pandas as pd
from tat_calculator import TATCalculator
import json
from datetime import datetime

def example_basic_usage():
    """Basic usage example"""
    print("=== Basic Usage Example ===\n")
    
    # Initialize calculator with JSON config
    calculator = TATCalculator('stages_config.json')
    
    # Process your Excel file
    input_file = 'ts_small.xlsx'
    output_file = 'ts_small_with_adjusted_timestamps.xlsx'
    
    # Run the calculation
    result_df = calculator.process_excel_file(input_file, output_file)
    
    # Show first few results
    print("Sample Results (first 5 rows):")
    print(result_df[['po_razin_id', 'adjusted_01. PO Approval Pending', 
                     'adjusted_02. Supplier Confirmation Pending']].head())
    
    return result_df


def example_single_po_calculation():
    """Example of calculating for a single PO"""
    print("\n=== Single PO Calculation Example ===\n")
    
    # Initialize calculator
    calculator = TATCalculator('stages_config.json')
    
    # Create sample PO data
    po_data = pd.Series({
        'po_razin_id': 'PO123456',
        'Status': '16. CI Payment Pending',
        'po_created_date': pd.to_datetime('2024-01-01'),
        'po_approval_date': pd.to_datetime('2024-01-02'),
        'supplier_confirmation_date': pd.to_datetime('2024-01-05'),
        'pi_invoice_approval_date': pd.to_datetime('2024-01-10'),
        'sm_signoff_ts': pd.to_datetime('2024-01-20'),
        'ci_invoice_approval_date': pd.to_datetime('2024-01-22'),
        'batch_created_ts': pd.to_datetime('2024-01-15'),
        'PLT': 30  # Production Lead Time
    })
    
    # Calculate all adjusted timestamps
    adjusted_timestamps = calculator.calculate_all_adjusted_timestamps(po_data)
    
    # Display results
    print(f"PO ID: {po_data['po_razin_id']}")
    print(f"Current Stage: {po_data['Status']}")
    print("\nAdjusted Timestamps:")
    
    for stage_id, timestamp in adjusted_timestamps.items():
        if timestamp:
            stage_name = calculator.stages_config['stages'][stage_id]['name']
            print(f"  {stage_name}: {timestamp.strftime('%Y-%m-%d')}")
    
    # Calculate TAT for active stage
    tat_days = calculator.calculate_tat_for_active_stage(po_data, po_data['Status'])
    print(f"\nTAT for active stage: {tat_days} days")


def example_custom_report():
    """Example of creating a custom report"""
    print("\n=== Custom Report Example ===\n")
    
    # Initialize calculator
    calculator = TATCalculator('stages_config.json')
    
    # Read Excel file
    df = calculator.read_excel_data('ts_small.xlsx')
    
    # Create custom report
    report_data = []
    
    for idx, row in df.iterrows():
        # Calculate adjusted timestamps
        adjusted = calculator.calculate_all_adjusted_timestamps(row)
        
        # Get current stage info
        current_stage = row.get('Status') or row.get('current_stage', '')
        
        # Find delays (where adjusted timestamp is more than X days ago)
        delays = []
        for stage_id, timestamp in adjusted.items():
            if timestamp and (datetime.now() - timestamp).days > 10:
                stage_name = calculator.stages_config['stages'][stage_id]['name']
                delay_days = (datetime.now() - timestamp).days
                delays.append(f"{stage_name} ({delay_days} days)")
        
        report_data.append({
            'PO_ID': row.get('po_razin_id', idx),
            'Current_Stage': current_stage,
            'Delayed_Stages': ', '.join(delays[:3]) if delays else 'None',
            'Total_Delays': len(delays)
        })
    
    # Create report dataframe
    report_df = pd.DataFrame(report_data)
    
    print("Delay Report Summary:")
    print(report_df.head(10))
    
    # Save report
    report_df.to_excel('custom_delay_report.xlsx', index=False)
    print("\nReport saved to: custom_delay_report.xlsx")


def example_modify_configuration():
    """Example of modifying configuration programmatically"""
    print("\n=== Modifying Configuration Example ===\n")
    
    # Load existing configuration
    with open('stages_config.json', 'r') as f:
        config = json.load(f)
    
    # Example: Change the buffer days for stage 2
    print("Original Stage 2 TAT Buffer:", config['stages']['2']['tat_buffer'])
    config['stages']['2']['tat_buffer'] = 3
    print("Modified Stage 2 TAT Buffer:", config['stages']['2']['tat_buffer'])
    
    # Example: Add a new condition to stage 3
    new_condition = {
        "if_exists": "po_created_date",
        "use_field": "po_created_date",
        "add_days": 5
    }
    config['stages']['3']['calculation']['conditions'].append(new_condition)
    print("\nAdded new fallback condition to Stage 3")
    
    # Save modified configuration
    with open('stages_config_modified.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    print("Modified configuration saved to: stages_config_modified.json")
    
    # Use modified configuration
    calculator = TATCalculator('stages_config_modified.json')
    print("\nCalculator initialized with modified configuration")


def example_validation_checks():
    """Example of data validation and quality checks"""
    print("\n=== Data Validation Example ===\n")
    
    calculator = TATCalculator('stages_config.json')
    df = calculator.read_excel_data('ts_small.xlsx')
    
    # Validation checks
    issues = []
    
    for idx, row in df.iterrows():
        po_id = row.get('po_razin_id', idx)
        
        # Check 1: Dates should be in chronological order
        date_sequence = [
            ('po_created_date', row.get('po_created_date')),
            ('po_approval_date', row.get('po_approval_date')),
            ('supplier_confirmation_date', row.get('supplier_confirmation_date')),
            ('pi_invoice_approval_date', row.get('pi_invoice_approval_date')),
            ('pi_payment_date', row.get('pi_payment_date'))
        ]
        
        for i in range(len(date_sequence) - 1):
            field1, date1 = date_sequence[i]
            field2, date2 = date_sequence[i + 1]
            
            if pd.notna(date1) and pd.notna(date2) and date1 > date2:
                issues.append({
                    'PO_ID': po_id,
                    'Issue': f'{field1} is after {field2}',
                    'Date1': date1,
                    'Date2': date2
                })
        
        # Check 2: Current stage should have corresponding date
        current_stage = row.get('Status', '')
        if current_stage:
            # Map stage to expected date field (simplified)
            stage_date_map = {
                '01. PO Approval Pending': 'po_created_date',
                '02. Supplier Confirmation Pending': 'po_approval_date',
                '04. PI Approval Pending': 'pi_invoice_approval_date',
                '05. PI Payment Pending': 'pi_payment_date'
            }
            
            expected_field = stage_date_map.get(current_stage)
            if expected_field and pd.isna(row.get(expected_field)):
                issues.append({
                    'PO_ID': po_id,
                    'Issue': f'Missing {expected_field} for stage {current_stage}',
                    'Date1': None,
                    'Date2': None
                })
    
    # Display validation results
    if issues:
        issues_df = pd.DataFrame(issues)
        print("Data Quality Issues Found:")
        print(issues_df)
        issues_df.to_excel('data_validation_issues.xlsx', index=False)
        print("\nIssues saved to: data_validation_issues.xlsx")
    else:
        print("No data quality issues found!")


def main():
    """Run all examples"""
    print("TAT Calculator Examples")
    print("=" * 50)
    
    # Run examples
    try:
        # 1. Basic usage
        result_df = example_basic_usage()
        
        # 2. Single PO calculation
        example_single_po_calculation()
        
        # 3. Custom report
        example_custom_report()
        
        # 4. Modify configuration
        example_modify_configuration()
        
        # 5. Data validation
        example_validation_checks()
        
        print("\n" + "=" * 50)
        print("All examples completed successfully!")
        
    except FileNotFoundError as e:
        print(f"\nError: {e}")
        print("Please ensure 'ts_small.xlsx' and 'stages_config.json' are in the current directory")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()