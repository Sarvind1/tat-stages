#!/usr/bin/env python3
"""
TAT Calculator with JSON Configuration
Reads Excel data and calculates adjusted timestamps for all stages
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
import json
from pathlib import Path
import logging
from pydantic import BaseModel, Field
import ast

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ProcessFlow(BaseModel):
    critical_path: bool
    parallel_processes: List[str]
    handoff_points: List[str]
    process_type: str
    team_owner: str

class FallbackCalculation(BaseModel):
    expression: str

class StageConfig(BaseModel):
    name: str
    preceding_stage: Optional[str] = None
    fallback_calculation: Optional[FallbackCalculation] = None
    process_flow: ProcessFlow
    lead_time: Optional[int] = Field(default=None, description="Number of days to add to the preceding stage's timestamp")

class StagesConfig(BaseModel):
    stages: Dict[str, StageConfig]

class TimestampResult(BaseModel):
    timestamp: Optional[datetime] = None
    formula: str
    stage_id: str
    source_stage: Optional[str] = None

class TATCalculator:
    """TAT Calculator using JSON configuration for stage dependencies"""
    
    def __init__(self, config_path: str):
        """Initialize with configuration"""
        try:
            self.stages_config = self._load_config(config_path)
            self._validate_config()
            self.calculated_adjustments = {}
        except Exception as e:
            logger.error(f"Error initializing TATCalculator: {str(e)}")
            raise
        
    def _load_config(self, config_path: str) -> StagesConfig:
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                config_data = json.load(f)
            return StagesConfig(**config_data)
        except Exception as e:
            logger.error(f"Error loading config: {str(e)}")
            raise
    
    def _validate_config(self):
        """Validate stage dependencies and ensure no circular references"""
        stages = self.stages_config.stages
        visited = set()
        temp = set()

        def visit(stage_id: str) -> bool:
            if stage_id in temp:
                return True  # Circular dependency found
            if stage_id in visited:
                return False
            
            temp.add(stage_id)
            stage = stages.get(stage_id)
            if stage and stage.preceding_stage:
                if visit(stage.preceding_stage):
                    return True
            
            temp.remove(stage_id)
            visited.add(stage_id)
            return False

        for stage_id in stages:
            if visit(stage_id):
                raise ValueError(f"Circular dependency detected involving stage {stage_id}")

    def _evaluate_expression(self, expression: str, po_row: pd.Series) -> Tuple[Optional[datetime], str]:
        """Evaluate a calculation expression"""
        try:
            # Parse the expression into an AST
            tree = ast.parse(expression, mode='eval')
            
            def evaluate_node(node):
                if isinstance(node, ast.Name):
                    # Handle field names
                    field_name = node.id
                    date_val = self._get_date_value(po_row, field_name)
                    if date_val is None:
                        raise ValueError(f"Field {field_name} not found or has no value")
                    return date_val
                
                elif isinstance(node, ast.Call):
                    # Handle function calls
                    func_name = node.func.id
                    args = [evaluate_node(arg) for arg in node.args]
                    
                    if func_name == '':
                        return max(args)
                    elif func_name == 'add_days':
                        if len(args) != 2:
                            raise ValueError("add_days requires exactly 2 arguments")
                        date, days = args
                        if not isinstance(days, (int, float)):
                            days = int(days)
                        return date + timedelta(days=days)
                    else:
                        raise ValueError(f"Unknown function: {func_name}")
                
                elif isinstance(node, ast.Constant):
                    # Handle constants
                    return node.value
                
                else:
                    raise ValueError(f"Unsupported expression type: {type(node)}")
            
            result = evaluate_node(tree.body)
            return result, expression
            
        except Exception as e:
            logger.error(f"Error evaluating expression '{expression}': {str(e)}")
            return None, f"Error in expression: {str(e)}"

    def calculate_adjusted_timestamp(self, stage_id: str, po_row: pd.Series) -> Tuple[Optional[datetime], str]:
        """Calculate adjusted timestamp for a specific stage"""
        try:
            stage = self.stages_config.stages[stage_id]
            precedence_timestamp = None
            precedence_formula = None
            actual_timestamp = None
            actual_field = None
            
            # Step 1: Calculate timestamp based on precedences
            if stage.preceding_stage:
                preceding_id = stage.preceding_stage
                if preceding_id not in self.calculated_adjustments:
                    timestamp, formula = self.calculate_adjusted_timestamp(preceding_id, po_row)
                    self.calculated_adjustments[preceding_id] = (timestamp, formula)
                else:
                    timestamp, formula = self.calculated_adjustments[preceding_id]
                
                if timestamp:
                    precedence_timestamp = timestamp
                    if hasattr(stage, 'lead_time') and stage.lead_time:
                        precedence_timestamp = timestamp + timedelta(days=stage.lead_time)
                        precedence_formula = f"precedence: Stage {preceding_id}'s timestamp + {stage.lead_time} days (formula: {formula})"
                    else:
                        precedence_formula = f"precedence: Stage {preceding_id}'s timestamp (formula: {formula})"
            
            # Step 2: Get actual timestamp if available
            if stage.fallback_calculation:
                # Extract the actual timestamp field from the fallback calculation
                # For max expressions, it's the first argument
                if 'max(' in stage.fallback_calculation.expression:
                    parts = stage.fallback_calculation.expression.split('max(')[1].rstrip(')').split(',')
                    actual_field = parts[0].strip()
                else:
                    # For non-max expressions, use the entire expression as the field
                    actual_field = stage.fallback_calculation.expression
                
                actual_timestamp = self._get_date_value(po_row, actual_field)
            
            # Step 3: Compare timestamps using max if both are available
            if precedence_timestamp is not None and actual_timestamp is not None:
                final_timestamp = max(precedence_timestamp, actual_timestamp)
                if final_timestamp == precedence_timestamp:
                    formula = f"max(precedence, actual): precedence used | {precedence_formula}"
                else:
                    formula = f"max(precedence, actual): actual used | actual: {actual_field} = {actual_timestamp}"
                return final_timestamp, formula
            elif precedence_timestamp is not None:
                formula = precedence_formula or "precedence only"
                return precedence_timestamp, formula
            elif actual_timestamp is not None:
                formula = f"actual only: {actual_field} = {actual_timestamp}"
                return actual_timestamp, formula
            
            # Step 4: If neither precedence nor actual timestamp is available, use fallback
            if stage.fallback_calculation:
                # For any stage, use the regular fallback calculation
                timestamp, formula = self._evaluate_expression(stage.fallback_calculation.expression, po_row)
                if timestamp and hasattr(stage, 'lead_time') and stage.lead_time:
                    timestamp = timestamp + timedelta(days=stage.lead_time)
                    formula = f"fallback: {formula} + {stage.lead_time} days"
                    return timestamp, formula
                return timestamp, f"fallback: {formula}"
            
            return None, "No data available and no preceding stage timestamps found"
        except Exception as e:
            logger.error(f"Error calculating adjusted timestamp for stage {stage_id}: {str(e)}")
            return None, f"Error in calculation: {str(e)}"
    
    def _get_date_value(self, po_row: pd.Series, field: str) -> Optional[datetime]:
        """Get date value from row, handling various formats"""
        try:
            if field not in po_row or pd.isna(po_row[field]):
                return None
            
            value = po_row[field]
            if isinstance(value, datetime):
                return value
            if isinstance(value, str):
                return pd.to_datetime(value)
            return None
        except Exception as e:
            logger.warning(f"Error getting date value for field {field}: {str(e)}")
            return None
    
    def calculate_all_adjusted_timestamps(self, po_row: pd.Series):
        """Calculate adjusted timestamps and reasoning for all stages, ensuring preceding stage's timestamp is calculated first."""
        adjusted_timestamps = {}
        reasoning = {}
        stages = self.stages_config.stages
        # Sort stages by their dependencies (using a DAG-like approach)
        sorted_stages = self._sort_stages_by_dependency(stages)
        for stage_id in sorted_stages:
            timestamp, formula = self.calculate_adjusted_timestamp(stage_id, po_row)
            adjusted_timestamps[stage_id] = timestamp
            reasoning[stage_id] = formula
        return adjusted_timestamps, reasoning

    def _sort_stages_by_dependency(self, stages):
        """Sort stages by their dependencies, ensuring preceding stages are calculated first."""
        # Create a mapping of stage_id to its preceding stages
        preceding_map = {stage_id: stage.preceding_stage for stage_id, stage in stages.items()}
        # Use a topological sort to order stages
        visited = set()
        temp = set()
        order = []

        def visit(stage_id):
            if stage_id in temp:
                raise ValueError(f"Circular dependency detected for stage {stage_id}")
            if stage_id in visited:
                return
            temp.add(stage_id)
            preceding = preceding_map.get(stage_id)
            if preceding:
                visit(preceding)
            temp.remove(stage_id)
            visited.add(stage_id)
            order.append(stage_id)

        for stage_id in stages:
            if stage_id not in visited:
                visit(stage_id)
        return order

    def calculate_tat(self, po_row: pd.Series) -> Dict[str, Any]:
        """Calculate TAT for a PO"""
        try:
            results = {}
            for stage_id, stage in self.stages_config.stages.items():
                timestamp, formula = self.calculate_adjusted_timestamp(stage_id, po_row)
                results[stage_id] = {
                    'name': stage.name,
                    'timestamp': timestamp,
                    'formula': formula
                }
            return results
        except Exception as e:
            logger.error(f"Error calculating TAT: {str(e)}")
            raise


def main():
    """Main execution function"""
    # Initialize calculator
    calculator = TATCalculator()
    
    # Example usage
    input_file = 'ts_small.xlsx'  # Your Excel file
    output_file = 'ts_small_with_adjusted_timestamps.xlsx'
    
    try:
        # Process Excel file
        result_df = calculator.process_excel_file(input_file, output_file)
        
        # Generate summary report
        summary = calculator.generate_summary_report(result_df)
        
        print("\nSummary Report:")
        print("=" * 60)
        print(summary.to_string(index=False))
        
        # Save summary
        summary.to_excel('tat_summary_report.xlsx', index=False)
        
        print(f"\nProcessing complete!")
        print(f"Full results: {output_file}")
        print(f"Summary report: tat_summary_report.xlsx")
        
    except Exception as e:
        logger.error(f"Error during processing: {e}")
        raise


if __name__ == "__main__":
    main()