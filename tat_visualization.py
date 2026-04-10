#!/usr/bin/env python3
"""
TAT Visualization and Analysis
Create visualizations for TAT calculations and stage dependencies
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import networkx as nx
import json
from typing import Dict, List, Optional
from tat_calculator import TATCalculator

# Set style for better-looking plots
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


class TATVisualizer:
    """Visualization tools for TAT analysis"""
    
    def __init__(self, calculator: TATCalculator):
        self.calculator = calculator
        self.config = calculator.stages_config
    
    def create_dependency_graph(self, output_file: str = 'stage_dependencies.png'):
        """Create a visual graph of stage dependencies"""
        G = nx.DiGraph()
        
        # Add nodes and edges
        for stage_id, stage_info in self.config['stages'].items():
            # Add node
            G.add_node(stage_id, label=stage_info['name'])
            
            # Add edges based on preceding stages
            preceding = stage_info.get('preceding_stage')
            if preceding:
                if isinstance(preceding, list):
                    # Multiple dependencies (OR condition)
                    for p in preceding:
                        G.add_edge(p, stage_id, style='dashed')
                else:
                    # Single dependency
                    G.add_edge(preceding, stage_id, style='solid')
        
        # Create layout
        plt.figure(figsize=(20, 12))
        
        # Use hierarchical layout
        pos = nx.spring_layout(G, k=3, iterations=50)
        
        # Draw nodes
        nx.draw_networkx_nodes(G, pos, node_color='lightblue', 
                              node_size=3000, alpha=0.9)
        
        # Draw edges
        solid_edges = [(u, v) for u, v, d in G.edges(data=True) if d.get('style') == 'solid']
        dashed_edges = [(u, v) for u, v, d in G.edges(data=True) if d.get('style') == 'dashed']
        
        nx.draw_networkx_edges(G, pos, edgelist=solid_edges, 
                              edge_color='gray', arrows=True, 
                              arrowsize=20, arrowstyle='->')
        nx.draw_networkx_edges(G, pos, edgelist=dashed_edges, 
                              edge_color='red', style='dashed', 
                              arrows=True, arrowsize=20, arrowstyle='->')
        
        # Draw labels
        labels = {node: f"{node}" for node in G.nodes()}
        nx.draw_networkx_labels(G, pos, labels, font_size=10)
        
        plt.title("Stage Dependencies Graph\n(Solid lines: single dependency, Dashed lines: OR conditions)", 
                 fontsize=16)
        plt.axis('off')
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Dependency graph saved to: {output_file}")
    
    def create_tat_distribution(self, df: pd.DataFrame, output_file: str = 'tat_distribution.png'):
        """Create TAT distribution visualization"""
        # Calculate TAT for each PO's active stage
        tat_data = []
        
        for idx, row in df.iterrows():
            current_stage = row.get('Status') or row.get('current_stage', '')
            if current_stage:
                tat_days = self.calculator.calculate_tat_for_active_stage(row, current_stage)
                if isinstance(tat_days, (int, float)) and tat_days >= 0:
                    tat_data.append({
                        'PO_ID': row.get('po_razin_id', idx),
                        'Stage': current_stage,
                        'TAT_Days': tat_days
                    })
        
        if not tat_data:
            print("No TAT data to visualize")
            return
        
        tat_df = pd.DataFrame(tat_data)
        
        # Create subplots
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Overall TAT distribution
        ax1 = axes[0, 0]
        tat_df['TAT_Days'].hist(bins=30, ax=ax1, color='skyblue', edgecolor='black')
        ax1.set_title('TAT Distribution (All Stages)', fontsize=14)
        ax1.set_xlabel('Days')
        ax1.set_ylabel('Count')
        ax1.axvline(tat_df['TAT_Days'].mean(), color='red', linestyle='--', 
                   label=f'Mean: {tat_df["TAT_Days"].mean():.1f} days')
        ax1.legend()
        
        # 2. TAT by Stage (top 10 stages by count)
        ax2 = axes[0, 1]
        stage_counts = tat_df['Stage'].value_counts().head(10)
        stage_tat = tat_df[tat_df['Stage'].isin(stage_counts.index)].groupby('Stage')['TAT_Days'].mean()
        stage_tat.plot(kind='barh', ax=ax2, color='lightcoral')
        ax2.set_title('Average TAT by Stage (Top 10)', fontsize=14)
        ax2.set_xlabel('Average Days')
        
        # 3. TAT Categories
        ax3 = axes[1, 0]
        tat_df['Category'] = pd.cut(tat_df['TAT_Days'], 
                                   bins=[0, 5, 10, 20, float('inf')],
                                   labels=['Normal (0-5)', 'Warning (5-10)', 
                                          'Critical (10-20)', 'Severe (>20)'])
        category_counts = tat_df['Category'].value_counts()
        colors = ['green', 'yellow', 'orange', 'red']
        category_counts.plot(kind='pie', ax=ax3, colors=colors, autopct='%1.1f%%')
        ax3.set_title('TAT Categories Distribution', fontsize=14)
        ax3.set_ylabel('')
        
        # 4. Time series if date available
        ax4 = axes[1, 1]
        if 'po_created_date' in df.columns:
            # Group by week
            df_with_tat = df.copy()
            df_with_tat['TAT'] = tat_df.set_index(tat_df.index)['TAT_Days']
            df_with_tat['Week'] = pd.to_datetime(df_with_tat['po_created_date']).dt.to_period('W')
            weekly_avg = df_with_tat.groupby('Week')['TAT'].mean()
            
            if not weekly_avg.empty:
                weekly_avg.plot(ax=ax4, marker='o', linewidth=2, markersize=8)
                ax4.set_title('Average TAT Trend (Weekly)', fontsize=14)
                ax4.set_xlabel('Week')
                ax4.set_ylabel('Average TAT (days)')
                ax4.tick_params(axis='x', rotation=45)
        else:
            ax4.text(0.5, 0.5, 'No date data available for trend analysis', 
                    ha='center', va='center', transform=ax4.transAxes)
            ax4.set_title('TAT Trend', fontsize=14)
        
        plt.suptitle('TAT Analysis Dashboard', fontsize=16, y=1.02)
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"TAT distribution saved to: {output_file}")
        
        # Print summary statistics
        print("\nTAT Summary Statistics:")
        print(f"  Total POs analyzed: {len(tat_df)}")
        print(f"  Average TAT: {tat_df['TAT_Days'].mean():.1f} days")
        print(f"  Median TAT: {tat_df['TAT_Days'].median():.1f} days")
        print(f"  Max TAT: {tat_df['TAT_Days'].max():.0f} days")
        print(f"  POs with TAT > 10 days: {(tat_df['TAT_Days'] > 10).sum()}")
        
        # Save calculated TATs to Excel for validation
        tat_df.to_excel('calculated_tats.xlsx', index=False)
        print("Calculated TATs saved to: calculated_tats.xlsx")
    
    def create_stage_timeline(self, po_row: pd.Series, output_file: str = None):
        """Create timeline visualization for a single PO"""
        # Calculate all adjusted timestamps
        adjusted_timestamps = self.calculator.calculate_all_adjusted_timestamps(po_row)
        
        # Prepare data for timeline
        timeline_data = []
        for stage_id, timestamp in adjusted_timestamps.items():
            if timestamp:
                stage_info = self.config['stages'][stage_id]
                timeline_data.append({
                    'Stage_ID': int(stage_id),
                    'Stage_Name': stage_info['name'],
                    'Timestamp': timestamp,
                    'Date_Str': timestamp.strftime('%Y-%m-%d')
                })
        
        if not timeline_data:
            print("No timeline data available for this PO")
            return
        
        # Sort by timestamp
        timeline_df = pd.DataFrame(timeline_data).sort_values('Timestamp')
        
        # Create timeline plot
        fig, ax = plt.subplots(figsize=(12, max(8, len(timeline_df) * 0.4)))
        
        # Plot timeline
        y_positions = range(len(timeline_df))
        ax.scatter(timeline_df['Timestamp'], y_positions, s=100, color='blue', zorder=2)
        
        # Add stage names
        for i, row in timeline_df.iterrows():
            ax.text(row['Timestamp'] + timedelta(days=1), 
                   timeline_df.index.get_loc(i),
                   f"{row['Stage_Name']} ({row['Date_Str']})", 
                   fontsize=9, va='center')
        
        # Highlight current stage
        current_stage = po_row.get('Status') or po_row.get('current_stage', '')
        if current_stage in timeline_df['Stage_Name'].values:
            current_idx = timeline_df[timeline_df['Stage_Name'] == current_stage].index[0]
            current_pos = timeline_df.index.get_loc(current_idx)
            ax.scatter(timeline_df.loc[current_idx, 'Timestamp'], 
                      current_pos, s=200, color='red', zorder=3, 
                      label='Current Stage')
        
        # Format plot
        ax.set_yticks(y_positions)
        ax.set_yticklabels(timeline_df['Stage_ID'])
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Stage Number', fontsize=12)
        ax.set_title(f'Stage Timeline for PO: {po_row.get("po_razin_id", "Unknown")}', 
                    fontsize=14)
        ax.grid(True, axis='x', alpha=0.3)
        
        # Add today's date line
        today = datetime.now()
        ax.axvline(today, color='green', linestyle='--', alpha=0.5, label='Today')
        
        ax.legend()
        
        plt.tight_layout()
        
        if output_file:
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            print(f"Timeline saved to: {output_file}")
        else:
            plt.show()
        
        plt.close()
    
    def create_bottleneck_analysis(self, df: pd.DataFrame, output_file: str = 'bottleneck_analysis.png'):
        """Identify and visualize bottleneck stages"""
        # Analyze which stages have the longest delays
        stage_delays = {}
        
        for idx, row in df.iterrows():
            adjusted_timestamps = self.calculator.calculate_all_adjusted_timestamps(row)
            
            # Calculate delay for each stage (difference from expected)
            for stage_id, timestamp in adjusted_timestamps.items():
                if timestamp:
                    stage_info = self.config['stages'][stage_id]
                    stage_name = stage_info['name']
                    
                    # Get the actual date field for this stage
                    date_field = None
                    calc_info = stage_info.get('calculation', {})
                    if calc_info.get('type') == 'direct':
                        date_field = calc_info.get('source_field')
                    elif 'conditions' in calc_info:
                        # Use first condition's field
                        date_field = calc_info['conditions'][0].get('use_field')
                    
                    if date_field:
                        actual_date = row.get(date_field)
                        if pd.notna(actual_date):
                            actual_date = pd.to_datetime(actual_date)
                            delay = (actual_date - timestamp).days
                            
                            if stage_name not in stage_delays:
                                stage_delays[stage_name] = []
                            stage_delays[stage_name].append(delay)
        
        if not stage_delays:
            print("No delay data available for bottleneck analysis")
            return
        
        # Calculate average delays
        avg_delays = {}
        for stage, delays in stage_delays.items():
            if delays:
                avg_delays[stage] = sum(delays) / len(delays)
        
        # Sort by average delay
        sorted_delays = sorted(avg_delays.items(), key=lambda x: x[1], reverse=True)[:15]
        
        # Create visualization
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        # Bar chart of average delays
        stages = [item[0] for item in sorted_delays]
        delays = [item[1] for item in sorted_delays]
        
        bars = ax1.barh(stages, delays, color='salmon')
        ax1.set_xlabel('Average Delay (days)', fontsize=12)
        ax1.set_title('Top 15 Bottleneck Stages by Average Delay', fontsize=14)
        
        # Color bars based on severity
        for i, (stage, delay) in enumerate(sorted_delays):
            if delay > 10:
                bars[i].set_color('darkred')
            elif delay > 5:
                bars[i].set_color('orange')
            else:
                bars[i].set_color('lightgreen')
        
        # Box plot for top 5 bottlenecks
        top_5_stages = [item[0] for item in sorted_delays[:5]]
        box_data = [stage_delays[stage] for stage in top_5_stages if stage in stage_delays]
        
        if box_data:
            ax2.boxplot(box_data, labels=top_5_stages, vert=False)
            ax2.set_xlabel('Delay Distribution (days)', fontsize=12)
            ax2.set_title('Delay Distribution for Top 5 Bottleneck Stages', fontsize=14)
            ax2.tick_params(axis='y', labelsize=9)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Bottleneck analysis saved to: {output_file}")
        
        # Print bottleneck summary
        print("\nBottleneck Summary:")
        print("Top 5 stages with highest average delays:")
        for i, (stage, delay) in enumerate(sorted_delays[:5], 1):
            print(f"  {i}. {stage}: {delay:.1f} days average delay")


def run_full_visualization(excel_file: str, config_file: str = 'stages_config.json'):
    """Run complete visualization suite"""
    print("TAT Visualization Suite")
    print("=" * 50)
    
    # Initialize calculator and visualizer
    calculator = TATCalculator(config_file)
    visualizer = TATVisualizer(calculator)
    
    # Read data
    print("\n1. Reading Excel data...")
    df = calculator.read_excel_data(excel_file)
    print(f"   Loaded {len(df)} POs")
    
    # Create visualizations
    print("\n2. Creating dependency graph...")
    visualizer.create_dependency_graph('stage_dependencies.png')
    
    print("\n3. Creating TAT distribution analysis...")
    visualizer.create_tat_distribution(df, 'tat_distribution.png')
    
    print("\n4. Creating sample PO timeline...")
    # Use first PO with sufficient data
    sample_po = None
    for idx, row in df.iterrows():
        if pd.notna(row.get('po_created_date')) and pd.notna(row.get('Status')):
            sample_po = row
            break
    
    if sample_po is not None:
        visualizer.create_stage_timeline(sample_po, 'sample_po_timeline.png')
    
    print("\n5. Creating bottleneck analysis...")
    visualizer.create_bottleneck_analysis(df, 'bottleneck_analysis.png')
    
    print("\n" + "=" * 50)
    print("Visualization complete! Generated files:")
    print("  - stage_dependencies.png")
    print("  - tat_distribution.png")
    print("  - sample_po_timeline.png")
    print("  - bottleneck_analysis.png")


def calculate_po_timestamps(po_id: str, df: pd.DataFrame, calculator: TATCalculator) -> None:
    """Calculate and save timestamps for a specific PO ID"""
    if po_id not in df['po_razin_id'].values:
        print(f"PO ID {po_id} not found in the dataset.")
        return
    po_row = df[df['po_razin_id'] == po_id].iloc[0]
    timestamps = calculator.calculate_all_adjusted_timestamps(po_row)
    timestamps_df = pd.DataFrame(list(timestamps.items()), columns=['Stage_ID', 'Timestamp'])
    timestamps_df.to_excel(f'calculated_ts_{po_id}.xlsx', index=False)
    print(f"Timestamps for PO {po_id} saved to: calculated_ts_{po_id}.xlsx")


if __name__ == "__main__":
    # Load data and initialize calculator
    df = pd.read_excel('ts_small.xlsx')
    calculator = TATCalculator('stages_config.json')
    
    # Example PO ID to calculate timestamps for
    po_id = "PO374147PROB-0001921"  # Updated PO ID
    calculate_po_timestamps(po_id, df, calculator)