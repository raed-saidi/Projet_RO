"""
Main Window Module
Contains the main application window and all UI logic
Operations Research Project - INSAT
"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTableWidget, QTableWidgetItem, QPushButton,
                             QLabel, QTextEdit, QTabWidget, QSpinBox, QDoubleSpinBox,
                             QGroupBox, QGridLayout, QMessageBox, QProgressBar,
                             QHeaderView, QComboBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QColor

from data_models import WeaponSystemsData
from optimization_solver import OptimizationThread
from ui_components import MplCanvas


class WeaponSystemsApp(QMainWindow):
    """Main application window for weapon systems selection optimization"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Weapon Systems Selection Optimizer - INSAT RO Project")
        self.setGeometry(100, 100, 1400, 900)
        
        # Initialize data
        self.data_model = WeaponSystemsData(n_systems=10)
        self.n_systems = self.data_model.n_systems
        
        # Setup UI
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Title
        title_label = QLabel("🎯 Defense Weapon Systems Selection Optimizer")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        # Subtitle
        subtitle_label = QLabel("Integer Linear Programming with Gurobi Solver")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(subtitle_label)
        
        # Tab widget for different sections
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_input_tab()
        self.create_results_tab()
        self.create_visualization_tab()
        
        # Control buttons
        control_layout = QHBoxLayout()
        
        self.load_test_button = QPushButton("📋 Load Test")
        self.load_test_button.setStyleSheet("background-color: #9b59b6; color: white; font-size: 14px; padding: 10px;")
        self.load_test_button.clicked.connect(self.load_test_scenario)
        control_layout.addWidget(self.load_test_button)
        
        self.solve_button = QPushButton("🚀 Solve Optimization")
        self.solve_button.setStyleSheet("background-color: #4CAF50; color: white; font-size: 14px; padding: 10px;")
        self.solve_button.clicked.connect(self.solve_optimization)
        control_layout.addWidget(self.solve_button)
        
        self.reset_button = QPushButton("🔄 Reset Data")
        self.reset_button.clicked.connect(self.reset_data)
        control_layout.addWidget(self.reset_button)
        
        self.export_button = QPushButton("📊 Export Results")
        self.export_button.clicked.connect(self.export_results)
        self.export_button.setEnabled(False)
        control_layout.addWidget(self.export_button)
        
        main_layout.addLayout(control_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
        # Status bar
        self.statusBar().showMessage("Ready to optimize")
        
    def create_input_tab(self):
        """Create the input data tab"""
        input_widget = QWidget()
        layout = QVBoxLayout(input_widget)
        
        # Budget input
        budget_group = QGroupBox("Budget Configuration")
        budget_layout = QHBoxLayout()
        budget_layout.addWidget(QLabel("Total Budget (Million USD):"))
        self.budget_spinbox = QDoubleSpinBox()
        self.budget_spinbox.setRange(100, 50000)
        self.budget_spinbox.setValue(self.data_model.budget)
        self.budget_spinbox.setSingleStep(100)
        self.budget_spinbox.setDecimals(0)
        budget_layout.addWidget(self.budget_spinbox)
        budget_layout.addStretch()
        budget_group.setLayout(budget_layout)
        layout.addWidget(budget_group)
        
        # Number of systems
        systems_layout = QHBoxLayout()
        systems_layout.addWidget(QLabel("Number of Weapon Systems:"))
        self.n_systems_spinbox = QSpinBox()
        self.n_systems_spinbox.setRange(5, 50)
        self.n_systems_spinbox.setValue(self.n_systems)
        self.n_systems_spinbox.valueChanged.connect(self.update_system_count)
        systems_layout.addWidget(self.n_systems_spinbox)
        systems_layout.addStretch()
        layout.addLayout(systems_layout)
        
        # Minimum capability requirement
        capability_group = QGroupBox("Minimum Total Capability Requirement")
        capability_group_layout = QHBoxLayout()
        capability_group_layout.addWidget(QLabel("Minimum operational capability:"))
        self.min_total_capability_spinbox = QDoubleSpinBox()
        self.min_total_capability_spinbox.setRange(0, 10000)
        self.min_total_capability_spinbox.setValue(self.data_model.min_requirements.get("total", 800))
        self.min_total_capability_spinbox.setDecimals(0)
        self.min_total_capability_spinbox.setSuffix(" units")
        capability_group_layout.addWidget(self.min_total_capability_spinbox)
        capability_group_layout.addStretch()
        capability_group.setLayout(capability_group_layout)
        layout.addWidget(capability_group)
        
        # Systems table
        layout.addWidget(QLabel("Weapon Systems Data:"))
        self.systems_table = QTableWidget()
        self.systems_table.setColumnCount(7)
        self.systems_table.setHorizontalHeaderLabels([
            "System Name", "Category", "Cost (M$)", "Effectiveness", 
            "Strategic Importance", "Capability", "Max Quantity"
        ])
        self.systems_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.populate_systems_table()
        layout.addWidget(self.systems_table)
        
        self.tab_widget.addTab(input_widget, "📝 Input Data")
        

    def create_results_tab(self):
        """Create the results display tab"""
        results_widget = QWidget()
        layout = QVBoxLayout(results_widget)
        
        # Summary section
        summary_group = QGroupBox("Optimization Summary")
        summary_layout = QGridLayout()
        
        summary_layout.addWidget(QLabel("Status:"), 0, 0)
        self.status_label = QLabel("Not solved yet")
        self.status_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        summary_layout.addWidget(self.status_label, 0, 1)
        
        summary_layout.addWidget(QLabel("Total Effectiveness Score:"), 1, 0)
        self.objective_label = QLabel("-")
        summary_layout.addWidget(self.objective_label, 1, 1)
        
        summary_layout.addWidget(QLabel("Total Cost:"), 2, 0)
        self.cost_label = QLabel("-")
        summary_layout.addWidget(self.cost_label, 2, 1)
        
        summary_layout.addWidget(QLabel("Budget Utilization:"), 3, 0)
        self.budget_util_label = QLabel("-")
        summary_layout.addWidget(self.budget_util_label, 3, 1)
        
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)
        
        # Selected systems table
        layout.addWidget(QLabel("Selected Weapon Systems:"))
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(6)
        self.results_table.setHorizontalHeaderLabels([
            "System Name", "Category", "Quantity", "Unit Cost (M$)", 
            "Total Cost (M$)", "Effectiveness"
        ])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.results_table)
        
        # Category distribution
        layout.addWidget(QLabel("Distribution by Category:"))
        self.category_text = QTextEdit()
        self.category_text.setMaximumHeight(150)
        self.category_text.setReadOnly(True)
        layout.addWidget(self.category_text)
        
        self.tab_widget.addTab(results_widget, "📊 Results")
        
    def create_visualization_tab(self):
        """Create the visualization tab"""
        viz_widget = QWidget()
        layout = QVBoxLayout(viz_widget)
        
        # Chart type selector
        chart_layout = QHBoxLayout()
        chart_layout.addWidget(QLabel("Chart Type:"))
        self.chart_combo = QComboBox()
        self.chart_combo.addItems([
            "Cost Distribution",
            "Category Distribution", 
            "Effectiveness vs Cost"
        ])
        self.chart_combo.currentIndexChanged.connect(self.update_visualization)
        chart_layout.addWidget(self.chart_combo)
        chart_layout.addStretch()
        layout.addLayout(chart_layout)
        
        # Canvas for matplotlib
        self.canvas = MplCanvas(self, width=10, height=8, dpi=100)
        layout.addWidget(self.canvas)
        
        self.tab_widget.addTab(viz_widget, "📈 Visualization")
        
    def populate_systems_table(self):
        """Populate the systems table with data"""
        import random
        
        # Extended list of weapon systems with varied stats
        additional_weapons = [
            ("Javelin Missile", "Anti-Tank", 12, 82, 7, 95, 300),
            ("F-16 Fighter", "Air Superiority", 85, 88, 8, 95, 60),
            ("Black Hawk Helicopter", "Air Support", 35, 80, 7, 85, 50),
            ("C-130 Transport", "Logistics", 65, 60, 6, 70, 20),
            ("Stinger Missile", "Air Defense", 5, 75, 6, 65, 500),
            ("Bradley Fighting Vehicle", "Ground Forces", 6, 78, 6, 75, 250),
            ("Paladin Artillery", "Artillery", 7, 72, 6, 68, 100),
            ("Reaper Drone", "Reconnaissance", 25, 78, 8, 88, 80),
            ("Tomahawk Missile", "Strike", 2, 92, 9, 110, 200),
            ("B-2 Bomber", "Strategic", 2100, 98, 10, 160, 2),
            ("F-22 Raptor", "Air Superiority", 150, 98, 10, 125, 35),
            ("Abrams M1A2", "Ground Forces", 10, 87, 7, 82, 180),
            ("Patriot PAC-3", "Air Defense", 180, 93, 9, 135, 18),
            ("HIMARS Rocket", "Artillery", 8, 85, 8, 95, 120),
            ("CH-47 Chinook", "Transport", 40, 65, 6, 75, 40),
            ("A-10 Warthog", "Close Air Support", 55, 86, 8, 90, 45),
            ("MLRS Artillery", "Artillery", 4, 80, 7, 88, 140),
            ("Stryker APC", "Ground Forces", 5, 70, 6, 72, 220),
            ("E-3 Sentry AWACS", "Intelligence", 270, 75, 9, 100, 8),
            ("Global Hawk Drone", "Reconnaissance", 130, 82, 8, 95, 12),
        ]
        
        self.systems_table.setRowCount(self.n_systems)
        
        for i in range(self.n_systems):
            # Use existing data if available, otherwise pick randomly from additional weapons
            if i < len(self.data_model.system_names):
                name = self.data_model.system_names[i]
                category = self.data_model.categories_list[i]
                cost = self.data_model.costs[i]
                effectiveness = self.data_model.effectiveness[i]
                strategic_importance = self.data_model.strategic_importance[i]
                capability = self.data_model.capabilities[i]
                max_qty = self.data_model.max_quantities[i]
            else:
                # Pick a random weapon from the extended list
                weapon = random.choice(additional_weapons)
                name, category, cost, effectiveness, strategic_importance, capability, max_qty = weapon
            
            # System name
            self.systems_table.setItem(i, 0, QTableWidgetItem(name))
            
            # Category
            self.systems_table.setItem(i, 1, QTableWidgetItem(category))
            
            # Cost
            self.systems_table.setItem(i, 2, QTableWidgetItem(str(cost)))
            
            # Effectiveness
            self.systems_table.setItem(i, 3, QTableWidgetItem(str(effectiveness)))
            
            # Strategic importance
            self.systems_table.setItem(i, 4, QTableWidgetItem(str(strategic_importance)))
            
            # Capability
            self.systems_table.setItem(i, 5, QTableWidgetItem(str(capability)))
            
            # Max quantity
            self.systems_table.setItem(i, 6, QTableWidgetItem(str(max_qty)))
    
    def update_system_count(self, value):
        """Update the number of systems"""
        self.n_systems = value
        self.populate_systems_table()
        
    def collect_data_from_ui(self):
        """Collect all data from UI elements"""
        data = {}
        
        # Basic parameters
        data['n_systems'] = self.n_systems
        data['budget'] = self.budget_spinbox.value()
        
        # System data from table
        data['costs'] = []
        data['effectiveness'] = []
        data['strategic_importance'] = []
        data['capabilities'] = []
        data['max_quantities'] = []
        data['categories'] = []
        data['quantities'] = []
        data['system_names'] = []
        
        for i in range(self.n_systems):
            # Handle None items
            name_item = self.systems_table.item(i, 0)
            cat_item = self.systems_table.item(i, 1)
            cost_item = self.systems_table.item(i, 2)
            eff_item = self.systems_table.item(i, 3)
            strat_item = self.systems_table.item(i, 4)
            cap_item = self.systems_table.item(i, 5)
            max_qty_item = self.systems_table.item(i, 6)
            
            data['system_names'].append(name_item.text() if name_item else f"System {i+1}")
            data['categories'].append(cat_item.text() if cat_item else "Other")
            data['costs'].append(float(cost_item.text()) if cost_item else 50.0)
            data['effectiveness'].append(float(eff_item.text()) if eff_item else 70.0)
            data['strategic_importance'].append(float(strat_item.text()) if strat_item else 5.0)
            data['capabilities'].append(float(cap_item.text()) if cap_item else 80.0)
            data['max_quantities'].append(int(max_qty_item.text()) if max_qty_item else 50)
            data['quantities'].append(1)  # Default quantity
        
        # Minimum requirements
        data['min_requirements'] = {
            'total': self.min_total_capability_spinbox.value()
        }
        
        return data
    
    def solve_optimization(self):
        """Start the optimization process"""
        self.solve_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.statusBar().showMessage("Solving optimization problem...")
        
        # Collect data
        data = self.collect_data_from_ui()
        
        # Create and start optimization thread
        self.opt_thread = OptimizationThread(data)
        self.opt_thread.finished.connect(self.on_optimization_finished)
        self.opt_thread.error.connect(self.on_optimization_error)
        self.opt_thread.progress.connect(self.progress_bar.setValue)
        self.opt_thread.start()
    
    def on_optimization_finished(self, result):
        """Handle optimization completion"""
        self.solve_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if result['status'] == 'optimal':
            self.display_results(result)
            self.statusBar().showMessage("Optimization completed successfully!", 5000)
            self.export_button.setEnabled(True)
            self.tab_widget.setCurrentIndex(1)  # Switch to results tab
        else:
            QMessageBox.warning(self, "No Solution", result.get('message', 'No feasible solution found.'))
            self.statusBar().showMessage("No feasible solution found", 5000)
    
    def on_optimization_error(self, error_msg):
        """Handle optimization error"""
        self.solve_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        QMessageBox.critical(self, "Optimization Error", f"An error occurred:\n{error_msg}")
        self.statusBar().showMessage("Optimization failed", 5000)
    
    def display_results(self, result):
        """Display optimization results"""
        self.current_result = result
        
        # Update summary
        self.status_label.setText("✅ Optimal Solution Found")
        self.status_label.setStyleSheet("color: green;")
        self.objective_label.setText(f"{result['total_effectiveness']:.2f}")
        self.cost_label.setText(f"${result['total_cost']:.2f} M")
        self.budget_util_label.setText(f"{result['budget_used_pct']:.1f}%")
        
        # Populate results table
        data = self.collect_data_from_ui()
        selected_systems = result['selected_systems']
        quantities = result['quantities']
        
        self.results_table.setRowCount(len(selected_systems))
        
        for idx, (sys_idx, qty) in enumerate(zip(selected_systems, quantities)):
            self.results_table.setItem(idx, 0, QTableWidgetItem(data['system_names'][sys_idx]))
            self.results_table.setItem(idx, 1, QTableWidgetItem(data['categories'][sys_idx]))
            self.results_table.setItem(idx, 2, QTableWidgetItem(str(qty)))
            self.results_table.setItem(idx, 3, QTableWidgetItem(f"${data['costs'][sys_idx]:.2f}"))
            total_cost = data['costs'][sys_idx] * qty
            self.results_table.setItem(idx, 4, QTableWidgetItem(f"${total_cost:.2f}"))
            self.results_table.setItem(idx, 5, QTableWidgetItem(str(data['effectiveness'][sys_idx])))
        
        # Category distribution
        cat_text = "Category Distribution:\n\n"
        for cat, count in result['category_distribution'].items():
            cat_text += f"• {cat}: {count} units\n"
        self.category_text.setText(cat_text)
        
        # Update visualization
        self.update_visualization()
    
    def update_visualization(self):
        """Update the visualization based on selected chart type"""
        if not hasattr(self, 'current_result'):
            return
        
        chart_type = self.chart_combo.currentText()
        self.canvas.axes.clear()
        
        data = self.collect_data_from_ui()
        result = self.current_result
        
        if chart_type == "Cost Distribution":
            # Pie chart of cost distribution
            selected_systems = result['selected_systems']
            quantities = result['quantities']
            
            labels = [data['system_names'][i] for i in selected_systems]
            costs = [data['costs'][i] * qty for i, qty in zip(selected_systems, quantities)]
            
            self.canvas.axes.pie(costs, labels=labels, autopct='%1.1f%%', startangle=90)
            self.canvas.axes.set_title('Cost Distribution by System')
            
        elif chart_type == "Category Distribution":
            # Donut chart of category distribution
            categories = list(result['category_distribution'].keys())
            counts = list(result['category_distribution'].values())
            
            wedges, texts, autotexts = self.canvas.axes.pie(counts, labels=categories, autopct='%1.1f%%', 
                                                              startangle=90, wedgeprops=dict(width=0.5))
            # Make percentage text bold and white
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
            self.canvas.axes.set_title('Weapon Systems by Category')
            
        elif chart_type == "Effectiveness vs Cost":
            # Scatter plot
            selected_systems = result['selected_systems']
            
            x = [data['costs'][i] for i in selected_systems]
            y = [data['effectiveness'][i] for i in selected_systems]
            labels = [data['system_names'][i] for i in selected_systems]
            
            self.canvas.axes.scatter(x, y, s=100, alpha=0.6, c='red')
            for i, label in enumerate(labels):
                self.canvas.axes.annotate(label, (x[i], y[i]), fontsize=8)
            
            self.canvas.axes.set_xlabel('Cost (Million USD)')
            self.canvas.axes.set_ylabel('Effectiveness Score')
            self.canvas.axes.set_title('Effectiveness vs Cost Analysis')
            self.canvas.axes.grid(True, alpha=0.3)
        
        self.canvas.figure.tight_layout()
        self.canvas.draw()
    
    def reset_data(self):
        """Reset all data to defaults"""
        reply = QMessageBox.question(self, 'Reset Data', 
                                    'Are you sure you want to reset all data to defaults?',
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # Reset data model
            self.data_model.init_default_data()
            self.n_systems = self.data_model.n_systems
            
            # Update UI components
            self.budget_spinbox.setValue(self.data_model.budget)
            self.n_systems_spinbox.setValue(self.n_systems)
            self.min_total_capability_spinbox.setValue(self.data_model.min_requirements.get("total", 800))
            self.populate_systems_table()
            
            # Clear results if any
            if hasattr(self, 'current_result'):
                delattr(self, 'current_result')
            self.results_table.setRowCount(0)
            self.category_text.clear()
            self.status_label.setText("Not solved yet")
            self.status_label.setStyleSheet("")
            self.objective_label.setText("-")
            self.cost_label.setText("-")
            self.budget_util_label.setText("-")
            self.export_button.setEnabled(False)
            self.canvas.axes.clear()
            self.canvas.draw()
            
            self.statusBar().showMessage("Data reset to defaults", 3000)
    
    def export_results(self):
        """Export results to a text file"""
        if not hasattr(self, 'current_result'):
            return
        
        try:
            with open('optimization_results.txt', 'w') as f:
                f.write("=" * 60 + "\n")
                f.write("WEAPON SYSTEMS SELECTION OPTIMIZATION RESULTS\n")
                f.write("=" * 60 + "\n\n")
                
                result = self.current_result
                data = self.collect_data_from_ui()
                
                f.write(f"Status: {result['status'].upper()}\n")
                f.write(f"Total Effectiveness Score: {result['total_effectiveness']:.2f}\n")
                f.write(f"Total Cost: ${result['total_cost']:.2f} Million\n")
                f.write(f"Budget: ${data['budget']:.2f} Million\n")
                f.write(f"Budget Utilization: {result['budget_used_pct']:.1f}%\n\n")
                
                f.write("Selected Weapon Systems:\n")
                f.write("-" * 60 + "\n")
                
                for sys_idx, qty in zip(result['selected_systems'], result['quantities']):
                    name = data['system_names'][sys_idx]
                    cat = data['categories'][sys_idx]
                    cost = data['costs'][sys_idx]
                    eff = data['effectiveness'][sys_idx]
                    total = cost * qty
                    
                    f.write(f"\n{name}\n")
                    f.write(f"  Category: {cat}\n")
                    f.write(f"  Quantity: {qty} units\n")
                    f.write(f"  Unit Cost: ${cost:.2f}M\n")
                    f.write(f"  Total Cost: ${total:.2f}M\n")
                    f.write(f"  Effectiveness: {eff}\n")
                
                f.write("\n" + "-" * 60 + "\n")
                f.write("\nCategory Distribution:\n")
                for cat, count in result['category_distribution'].items():
                    f.write(f"  {cat}: {count} units\n")
            
            QMessageBox.information(self, "Export Successful", 
                                  "Results exported to optimization_results.txt")
            self.statusBar().showMessage("Results exported", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export results:\n{str(e)}")
    
    def load_test_scenario(self):
        """Load a test scenario for quick demo"""
        # Set budget
        self.budget_spinbox.setValue(5000)
        
        # Set minimum capability
        self.min_total_capability_spinbox.setValue(500)
        
        # Set number of systems
        self.n_systems_spinbox.setValue(5)
        
        # Update the data model
        self.data_model.n_systems = 5
        self.data_model.budget = 5000
        
        # Test weapon systems
        test_systems = [
            ("Fighter Jet F-35", "Air", 120, 95, 90, 85, 10),
            ("Battle Tank M1A2", "Land", 8, 80, 75, 70, 50),
            ("Destroyer DDG-51", "Naval", 1800, 90, 95, 90, 3),
            ("Missile System", "Air Defense", 150, 85, 80, 75, 20),
            ("Helicopter AH-64", "Air", 35, 75, 70, 65, 30)
        ]
        
        self.data_model.system_names = [s[0] for s in test_systems]
        self.data_model.categories = [s[1] for s in test_systems]
        self.data_model.costs = [s[2] for s in test_systems]
        self.data_model.effectiveness = [s[3] for s in test_systems]
        self.data_model.strategic_importance = [s[4] for s in test_systems]
        self.data_model.capability = [s[5] for s in test_systems]
        self.data_model.max_quantity = [s[6] for s in test_systems]
        
        self.n_systems = 5
        self.populate_systems_table()
        
        QMessageBox.information(self, "Test Loaded",
            "Test scenario loaded:\n- Budget: $5000M\n- 5 weapon systems\n- Min capability: 500\n\nClick 'Solve Optimization' to find optimal selection!")
        self.statusBar().showMessage("Test scenario loaded", 3000)
