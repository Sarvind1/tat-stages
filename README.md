# TAT Stages - Procurement Turnaround Time Calculator

A Python-based system for calculating and visualizing Turnaround Time (TAT) metrics across procurement workflow stages. TAT-Stages analyzes Purchase Order (PO) progression through multiple stages, accounting for dependencies, lead times, and fallback calculations to provide accurate timeline projections.

## Key Features

- **JSON-based Configuration**: Define stage dependencies, process flows, and fallback calculations in a flexible JSON format
- **Intelligent Timestamp Calculation**: Automatically calculates adjusted timestamps considering stage dependencies and lead times
- **Circular Dependency Detection**: Validates configuration to prevent circular references in stage workflows
- **Comprehensive Visualizations**:
  - Stage dependency graphs with relationship mapping
  - TAT distribution analysis across all POs
  - Individual PO timeline visualization
  - Bottleneck analysis identifying slowest stages
- **Excel Integration**: Process bulk PO data from Excel files and export results
- **Extensible Architecture**: Pydantic-based validation with configurable stage logic

## Tech Stack

- **Python 3.7+**
- **pandas** (2.0.0+) - Data processing and Excel I/O
- **numpy** (1.24.0+) - Numerical operations
- **matplotlib** (3.7.0+) - Core visualization
- **seaborn** (0.12.0+) - Statistical visualization
- **networkx** (3.1+) - Dependency graph visualization
- **pydantic** - Configuration validation
- **openpyxl** (3.1.0+) - Excel file handling

## Setup Instructions

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/tat-stages.git
cd tat-stages
```

### 2. Create Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment (Optional)
```bash
cp .env.example .env
# Edit .env if you have external integrations
```

### 5. Prepare Your Data
- Place your PO Excel file in the project root (e.g., `ts_small.xlsx`)
- Ensure your `stages_config.json` is properly configured with your stage definitions

## Usage

### Basic Usage - Calculate TAT for Excel File
```python
from tat_calculator import TATCalculator

# Initialize calculator with your config
calculator = TATCalculator('stages_config.json')

# Process Excel file
input_file = 'ts_small.xlsx'
output_file = 'results.xlsx'
result_df = calculator.process_excel_file(input_file, output_file)

print("Processing complete!")
```

### Single PO Calculation
```python
import pandas as pd
from tat_calculator import TATCalculator

calculator = TATCalculator('stages_config.json')

# Load data
df = pd.read_excel('ts_small.xlsx')
po_row = df[df['po_razin_id'] == 'PO374147PROB-0001921'].iloc[0]

# Calculate all adjusted timestamps
adjusted_timestamps, reasoning = calculator.calculate_all_adjusted_timestamps(po_row)

for stage_id, timestamp in adjusted_timestamps.items():
    if timestamp:
        stage_name = calculator.stages_config.stages[stage_id].name
        print(f"{stage_name}: {timestamp.strftime('%Y-%m-%d')}")
```

### Visualizations
```python
from tat_visualization import TATVisualizer, run_full_visualization

# Run complete visualization suite
run_full_visualization('ts_small.xlsx', 'stages_config.json')

# Or use visualizer directly
calculator = TATCalculator('stages_config.json')
visualizer = TATVisualizer(calculator)
visualizer.create_dependency_graph('stage_dependencies.png')
visualizer.create_bottleneck_analysis(df, 'bottleneck_analysis.png')
```

### Run Tests
```bash
python test_tat_calculator.py
```

### Run Examples
```bash
python usage_examples.py
```

## Configuration

### Stage Configuration Format
Edit `stages_config.json` to define your stages:

```json
{
  "stages": {
    "01": {
      "name": "PO Approval Pending",
      "preceding_stage": null,
      "fallback_calculation": {
        "expression": "po_created_date"
      },
      "process_flow": {
        "critical_path": true,
        "parallel_processes": [],
        "handoff_points": ["Procurement Team"],
        "process_type": "approval",
        "team_owner": "Procurement"
      },
      "lead_time": null
    },
    "02": {
      "name": "Supplier Confirmation Pending",
      "preceding_stage": "01",
      "fallback_calculation": {
        "expression": "supplier_confirmation_date"
      },
      "process_flow": {
        "critical_path": true,
        "parallel_processes": [],
        "handoff_points": ["Supplier"],
        "process_type": "external",
        "team_owner": "Supplier"
      },
      "lead_time": 2
    }
  }
}
```

**Key Configuration Fields**:
- `name`: Display name for the stage
- `preceding_stage`: ID of the stage that must complete first
- `fallback_calculation`: Expression to calculate timestamp if no precedence available
- `process_flow`: Metadata about the process (critical_path, team owner, etc.)
- `lead_time`: Days to add after the preceding stage completes

## Project Structure

```
tat-stages/
├── tat_calculator.py          # Core TAT calculation engine
├── tat_visualization.py       # Visualization and analysis tools
├── test_tat_calculator.py     # Unit tests
├── usage_examples.py          # Example usage patterns
├── calculate_po_timestamps.py # Utility script for single PO calculation
├── stages_config.json         # Stage configuration
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
├── .gitignore                # Git exclusions
└── README.md                 # This file
```

## Data Files

The project works with:
- **Input**: Excel files with PO data (po_razin_id, Status, date columns)
- **Output**: Calculated TATs, adjusted timestamps, visualizations
- **Config**: JSON file defining stage dependencies and calculations

## Visualizations Generated

1. **stage_dependencies.png** - Directed graph showing stage relationships
2. **tat_distribution.png** - TAT statistics across all POs (histograms, box plots)
3. **sample_po_timeline.png** - Timeline for individual PO progression
4. **bottleneck_analysis.png** - Identifies slowest/longest-running stages

## Testing

```bash
# Run test suite
python test_tat_calculator.py

# Run specific example
python -c "from usage_examples import example_basic_usage; example_basic_usage()"
```

## Features in Detail

### Circular Dependency Detection
Validates that stage dependencies don't create circular references:
```python
# Automatically detected during initialization
calculator = TATCalculator('stages_config.json')  # Raises ValueError if circular
```

### Expression Evaluation
Fallback calculations support expressions:
- Field names: `po_created_date`
- Max function: `max(field1, field2)`
- Date addition: `add_days(po_created_date, 5)`

### TAT Distribution Analysis
Analyzes:
- Overall TAT distribution
- Per-stage average TAT
- TAT category breakdowns (Normal/Warning/Critical/Severe)
- Weekly trends if date data available

### Bottleneck Identification
Identifies stages with longest delays:
- Top 15 bottleneck stages by average delay
- Delay distribution for top 5 stages
- Color-coded severity (green/yellow/orange/red)

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Make your changes
4. Run tests to ensure everything works
5. Commit with clear messages
6. Push to the branch
7. Create a Pull Request

## License

[Add your license here - MIT, Apache 2.0, etc.]

## Author

[Add your name/organization]

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check the examples in `usage_examples.py`
- Review the test cases in `test_tat_calculator.py`

## Version History

- **1.0.0** - Initial release with core TAT calculation and visualization features
