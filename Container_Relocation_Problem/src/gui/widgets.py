"""
Widgets personnalisés pour l'interface graphique
Inclut la visualisation des conteneurs et le terminal graphique
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QSpinBox, QDoubleSpinBox,
    QCheckBox, QGroupBox, QFormLayout, QFrame, QScrollArea,
    QSizePolicy, QHeaderView, QMessageBox, QComboBox
)
from PySide6.QtCore import Qt, Signal, QTimer, QSize, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QLinearGradient,
    QPainterPath, QRadialGradient
)
from typing import List, Dict, Tuple, Optional
import math


class ContainerWidget(QWidget):
    """Widget représentant un conteneur individuel"""
    
    def __init__(self, container_id: int, priority: int, 
                 weight: float = 1.0, fragile: bool = False,
                 hazardous: bool = False, parent=None):
        super().__init__(parent)
        self.container_id = container_id
        self.priority = priority
        self.weight = weight
        self.fragile = fragile
        self.hazardous = hazardous
        self.is_highlighted = False
        self.highlight_color = QColor(255, 255, 0)
        
        self.setMinimumSize(60, 40)
        self.setMaximumSize(100, 60)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect().adjusted(2, 2, -2, -2)
        
        # Couleur basée sur la priorité
        color = self._get_priority_color()
        
        # Dégradé
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, color.lighter(120))
        gradient.setColorAt(1, color.darker(110))
        
        # Contour
        if self.is_highlighted:
            painter.setPen(QPen(self.highlight_color, 3))
        else:
            painter.setPen(QPen(Qt.GlobalColor.black, 1))
        
        painter.setBrush(QBrush(gradient))
        painter.drawRoundedRect(rect, 5, 5)
        
        # Icônes spéciales
        icon_x = rect.right() - 15
        if self.fragile:
            painter.setPen(QPen(Qt.GlobalColor.red, 2))
            painter.drawText(icon_x, rect.top() + 15, "⚠")
        if self.hazardous:
            painter.setPen(QPen(QColor(255, 165, 0), 2))
            painter.drawText(icon_x, rect.bottom() - 5, "☢")
        
        # Texte
        painter.setPen(Qt.GlobalColor.white)
        font = QFont("Arial", 10, QFont.Weight.Bold)
        painter.setFont(font)
        
        text = f"P{self.priority}"
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        
    def _get_priority_color(self) -> QColor:
        """Retourne une couleur basée sur la priorité"""
        # Dégradé de vert (haute priorité) à rouge (basse priorité)
        max_priority = 20
        ratio = min(self.priority / max_priority, 1.0)
        
        r = int(50 + 180 * ratio)
        g = int(180 - 130 * ratio)
        b = 80
        
        return QColor(r, g, b)


class StackVisualization(QWidget):
    """Widget de visualisation d'une pile de conteneurs"""
    
    container_clicked = Signal(int, int)  # (stack_idx, container_priority)
    
    def __init__(self, stack_idx: int, max_height: int = 6, parent=None):
        super().__init__(parent)
        self.stack_idx = stack_idx
        self.max_height = max_height
        self.containers: List[int] = []
        self.container_attrs: Dict[int, dict] = {}
        self.highlighted_container: Optional[int] = None
        self.is_target_stack = False
        self.is_source_stack = False
        
        self.setMinimumSize(80, 300)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        
    def set_containers(self, containers: List[int], attrs: Dict[int, dict] = None):
        """Définit les conteneurs de la pile"""
        self.containers = containers
        self.container_attrs = attrs or {}
        self.update()
        
    def highlight_container(self, priority: int):
        """Met en surbrillance un conteneur"""
        self.highlighted_container = priority
        self.update()
        
    def clear_highlight(self):
        """Efface la surbrillance"""
        self.highlighted_container = None
        self.is_target_stack = False
        self.is_source_stack = False
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        width = self.width()
        height = self.height()
        
        container_width = width - 20
        container_height = 45
        spacing = 5
        
        # Dessiner le sol
        ground_y = height - 30
        painter.setPen(QPen(QColor(100, 100, 100), 2))
        painter.setBrush(QBrush(QColor(60, 60, 60)))
        painter.drawRect(5, ground_y, width - 10, 25)
        
        # Numéro de pile
        painter.setPen(Qt.GlobalColor.white)
        font = QFont("Arial", 10, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(5, ground_y, width - 10, 25, 
                        Qt.AlignmentFlag.AlignCenter, f"Pile {self.stack_idx + 1}")
        
        # Couleur de fond si pile spéciale
        if self.is_target_stack:
            painter.fillRect(5, 50, width - 10, ground_y - 55, 
                           QColor(0, 255, 0, 30))
        elif self.is_source_stack:
            painter.fillRect(5, 50, width - 10, ground_y - 55,
                           QColor(255, 200, 0, 30))
        
        # Dessiner les conteneurs
        for i, priority in enumerate(self.containers):
            y = ground_y - (i + 1) * (container_height + spacing)
            x = 10
            
            attrs = self.container_attrs.get(priority, {})
            
            # Couleur du conteneur
            color = self._get_container_color(priority, attrs)
            
            # Vérifier si surbrillance
            is_highlighted = (priority == self.highlighted_container)
            
            # Dégradé 3D
            gradient = QLinearGradient(x, y, x + container_width, y + container_height)
            gradient.setColorAt(0, color.lighter(130))
            gradient.setColorAt(0.5, color)
            gradient.setColorAt(1, color.darker(120))
            
            # Contour
            if is_highlighted:
                painter.setPen(QPen(QColor(255, 255, 0), 3))
            else:
                painter.setPen(QPen(Qt.GlobalColor.black, 1))
            
            painter.setBrush(QBrush(gradient))
            
            # Rectangle avec coins arrondis (aspect conteneur)
            rect = QRectF(x, y, container_width, container_height)
            painter.drawRoundedRect(rect, 5, 5)
            
            # Rainures du conteneur
            painter.setPen(QPen(color.darker(150), 1))
            for j in range(1, 4):
                line_x = x + j * container_width / 4
                painter.drawLine(int(line_x), int(y + 5), 
                               int(line_x), int(y + container_height - 5))
            
            # Texte: ID du conteneur + poids
            painter.setPen(Qt.GlobalColor.white)
            font = QFont("Arial", 11, QFont.Weight.Bold)
            painter.setFont(font)
            
            # Afficher ID et poids
            weight = attrs.get('weight', 20.0)
            text_id = str(priority)
            painter.drawText(rect.adjusted(0, 2, 0, -10), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, text_id)
            
            # Poids en plus petit en bas
            font_small = QFont("Arial", 8)
            painter.setFont(font_small)
            painter.setPen(QColor(255, 255, 200))
            weight_text = f"{weight:.0f}kg"
            painter.drawText(rect.adjusted(0, 10, 0, -2), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom, weight_text)
            
            # Indicateurs spéciaux
            indicator_x = x + container_width - 18
            if attrs.get('fragile', False):
                painter.setPen(QPen(Qt.GlobalColor.red, 2))
                font = QFont("Arial", 10)
                painter.setFont(font)
                painter.drawText(int(indicator_x), int(y + 15), "!")
            
            if attrs.get('hazardous', False):
                painter.setPen(QPen(QColor(255, 165, 0), 2))
                painter.drawText(int(indicator_x), int(y + container_height - 8), "☢")
        
        # Ligne de hauteur maximale
        max_y = ground_y - self.max_height * (container_height + spacing)
        painter.setPen(QPen(QColor(255, 0, 0, 100), 2, Qt.PenStyle.DashLine))
        painter.drawLine(5, int(max_y), width - 5, int(max_y))
        
        # Indicateur de capacité
        used = len(self.containers)
        capacity_text = f"{used}/{self.max_height}"
        painter.setPen(QColor(150, 150, 150))
        font = QFont("Arial", 8)
        painter.setFont(font)
        painter.drawText(5, 15, capacity_text)
        
    def _get_container_color(self, priority: int, attrs: dict) -> QColor:
        """Retourne la couleur d'un conteneur basée sur son poids"""
        if attrs.get('hazardous', False):
            return QColor(180, 80, 80)  # Rouge foncé pour dangereux
        if attrs.get('fragile', False):
            return QColor(80, 120, 180)  # Bleu pour fragile
        
        # Couleur basée sur le POIDS (pas la priorité)
        # Léger (10kg) = Vert, Lourd (60kg) = Rouge
        weight = attrs.get('weight', 20.0)
        min_weight = 10.0
        max_weight = 60.0
        
        # Normaliser le poids entre 0 et 1
        ratio = (weight - min_weight) / (max_weight - min_weight)
        ratio = max(0, min(1, ratio))  # Clamp entre 0 et 1
        
        # Gradient: Vert (léger) -> Jaune (moyen) -> Orange -> Rouge (lourd)
        if ratio < 0.33:
            # Vert vers Jaune
            r = int(80 + 175 * (ratio / 0.33))
            g = 180
            b = 50
        elif ratio < 0.66:
            # Jaune vers Orange
            r = 255
            g = int(180 - 80 * ((ratio - 0.33) / 0.33))
            b = 50
        else:
            # Orange vers Rouge
            r = 255
            g = int(100 - 50 * ((ratio - 0.66) / 0.34))
            b = int(50 + 30 * ((ratio - 0.66) / 0.34))
        
        return QColor(r, g, b)
    
    def mousePressEvent(self, event):
        """Gère le clic sur un conteneur"""
        if not self.containers:
            return
        
        height = self.height()
        ground_y = height - 30
        container_height = 45
        spacing = 5
        
        click_y = event.position().y()
        
        for i, priority in enumerate(self.containers):
            y = ground_y - (i + 1) * (container_height + spacing)
            if y <= click_y <= y + container_height:
                self.container_clicked.emit(self.stack_idx, priority)
                break


class TerminalVisualization(QWidget):
    """Widget de visualisation complète du terminal portuaire"""
    
    def __init__(self, num_stacks: int = 4, max_height: int = 6, parent=None):
        super().__init__(parent)
        self.num_stacks = num_stacks
        self.max_height = max_height
        self.stack_widgets: List[StackVisualization] = []
        
        self._setup_ui()
        
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Créer les widgets de pile
        for i in range(self.num_stacks):
            stack_widget = StackVisualization(i, self.max_height)
            self.stack_widgets.append(stack_widget)
            layout.addWidget(stack_widget)
        
        layout.addStretch()
        
    def set_configuration(self, stacks: List[List[int]], 
                         container_attrs: Dict[int, dict] = None):
        """Met à jour la configuration du terminal"""
        # Réajuster le nombre de piles si nécessaire
        while len(self.stack_widgets) < len(stacks):
            stack_widget = StackVisualization(len(self.stack_widgets), self.max_height)
            self.stack_widgets.append(stack_widget)
            self.layout().insertWidget(len(self.stack_widgets) - 1, stack_widget)
        
        while len(self.stack_widgets) > len(stacks):
            widget = self.stack_widgets.pop()
            self.layout().removeWidget(widget)
            widget.deleteLater()
        
        # Mettre à jour chaque pile
        for i, stack_data in enumerate(stacks):
            self.stack_widgets[i].set_containers(stack_data, container_attrs or {})
        
        self.num_stacks = len(stacks)
        
    def highlight_move(self, from_stack: int, to_stack: int, container_priority: int):
        """Met en surbrillance un mouvement"""
        self.clear_highlights()
        
        if 0 <= from_stack < len(self.stack_widgets):
            self.stack_widgets[from_stack].is_source_stack = True
            self.stack_widgets[from_stack].highlight_container(container_priority)
        
        if 0 <= to_stack < len(self.stack_widgets):
            self.stack_widgets[to_stack].is_target_stack = True
        
        for w in self.stack_widgets:
            w.update()
            
    def clear_highlights(self):
        """Efface toutes les surbrillances"""
        for w in self.stack_widgets:
            w.clear_highlight()


class DataInputWidget(QWidget):
    """Widget simplifié pour la saisie des données du problème"""
    
    data_changed = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.container_table = None
        self._setup_ui()
        
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # === PARAMÈTRES SIMPLES (une ligne) ===
        params_widget = QWidget()
        params_layout = QHBoxLayout(params_widget)
        params_layout.setContentsMargins(0, 0, 0, 0)
        params_layout.setSpacing(15)
        
        # Nombre de piles
        lbl1 = QLabel("Piles:")
        lbl1.setStyleSheet("font-weight: bold; color: #333;")
        self.num_stacks_spin = QSpinBox()
        self.num_stacks_spin.setRange(2, 10)
        self.num_stacks_spin.setValue(4)
        self.num_stacks_spin.setFixedWidth(60)
        self.num_stacks_spin.valueChanged.connect(self._on_params_changed)
        
        # Hauteur max
        lbl2 = QLabel("Hauteur max:")
        lbl2.setStyleSheet("font-weight: bold; color: #333;")
        self.max_height_spin = QSpinBox()
        self.max_height_spin.setRange(3, 15)
        self.max_height_spin.setValue(6)
        self.max_height_spin.setFixedWidth(60)
        
        params_layout.addWidget(lbl1)
        params_layout.addWidget(self.num_stacks_spin)
        params_layout.addWidget(lbl2)
        params_layout.addWidget(self.max_height_spin)
        params_layout.addStretch()
        
        layout.addWidget(params_widget)
        
        # === CONFIGURATION DES PILES ===
        stacks_label = QLabel("📦 Configuration des Piles")
        stacks_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #2E7D32; margin-top: 5px;")
        layout.addWidget(stacks_label)
        
        # Table pour les piles (compacte)
        self.stacks_table = QTableWidget()
        self.stacks_table.setColumnCount(2)
        self.stacks_table.setHorizontalHeaderLabels(["Pile", "Conteneurs (ex: 1,2,3)"])
        self.stacks_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.stacks_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.stacks_table.setColumnWidth(0, 60)
        self.stacks_table.verticalHeader().setVisible(False)
        self.stacks_table.setMaximumHeight(150)
        self.stacks_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: white;
            }
            QHeaderView::section {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 5px;
                border: none;
            }
        """)
        self._update_stacks_table()
        layout.addWidget(self.stacks_table)
        
        # === BOUTONS DE GÉNÉRATION (ligne compacte) ===
        btn_widget = QWidget()
        btn_layout = QHBoxLayout(btn_widget)
        btn_layout.setContentsMargins(0, 5, 0, 5)
        btn_layout.setSpacing(8)
        
        btn_style = """
            QPushButton {
                padding: 6px 12px;
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
                border-color: #4CAF50;
            }
        """
        
        random_btn = QPushButton("🎲 Aléatoire")
        random_btn.setStyleSheet(btn_style)
        random_btn.clicked.connect(self._generate_random)
        
        example_btn = QPushButton("📋 Exemple")
        example_btn.setStyleSheet(btn_style)
        example_btn.clicked.connect(self._load_example)
        
        clear_btn = QPushButton("🗑️ Effacer")
        clear_btn.setStyleSheet(btn_style)
        clear_btn.clicked.connect(self._clear_all)
        
        btn_layout.addWidget(random_btn)
        btn_layout.addWidget(example_btn)
        btn_layout.addWidget(clear_btn)
        btn_layout.addStretch()
        
        layout.addWidget(btn_widget)
        
        # === Attributs avancés (masqués par défaut) ===
        self.advanced_visible = False
        
        self.toggle_advanced_btn = QPushButton("⚙️ Options avancées ▼")
        self.toggle_advanced_btn.setStyleSheet("""
            QPushButton {
                padding: 5px;
                background-color: transparent;
                border: none;
                color: #666;
                font-size: 11px;
                text-align: left;
            }
            QPushButton:hover {
                color: #4CAF50;
            }
        """)
        self.toggle_advanced_btn.clicked.connect(self._toggle_advanced)
        layout.addWidget(self.toggle_advanced_btn)
        
        # Container pour les options avancées
        self.advanced_widget = QWidget()
        self.advanced_widget.setVisible(False)
        adv_layout = QVBoxLayout(self.advanced_widget)
        adv_layout.setContentsMargins(0, 0, 0, 0)
        adv_layout.setSpacing(5)
        
        # Coûts
        cost_widget = QWidget()
        cost_layout = QHBoxLayout(cost_widget)
        cost_layout.setContentsMargins(0, 0, 0, 0)
        
        lbl3 = QLabel("Coût mouvement:")
        lbl3.setStyleSheet("color: #555; font-size: 11px;")
        self.crane_cost_spin = QDoubleSpinBox()
        self.crane_cost_spin.setRange(0.1, 100.0)
        self.crane_cost_spin.setValue(1.0)
        self.crane_cost_spin.setFixedWidth(70)
        
        lbl4 = QLabel("Pénalité fragile:")
        lbl4.setStyleSheet("color: #555; font-size: 11px;")
        self.fragile_penalty_spin = QDoubleSpinBox()
        self.fragile_penalty_spin.setRange(0.0, 50.0)
        self.fragile_penalty_spin.setValue(2.0)
        self.fragile_penalty_spin.setFixedWidth(70)
        
        cost_layout.addWidget(lbl3)
        cost_layout.addWidget(self.crane_cost_spin)
        cost_layout.addWidget(lbl4)
        cost_layout.addWidget(self.fragile_penalty_spin)
        cost_layout.addStretch()
        
        adv_layout.addWidget(cost_widget)
        
        # Table des attributs
        self.container_table = QTableWidget()
        self.container_table.setColumnCount(4)
        self.container_table.setHorizontalHeaderLabels(["ID", "Poids", "Fragile", "Danger"])
        self.container_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.container_table.setMaximumHeight(100)
        self.container_table.verticalHeader().setVisible(False)
        adv_layout.addWidget(self.container_table)
        
        update_btn = QPushButton("Charger attributs")
        update_btn.setStyleSheet(btn_style)
        update_btn.clicked.connect(self._update_container_attrs)
        adv_layout.addWidget(update_btn)
        
        layout.addWidget(self.advanced_widget)
        layout.addStretch()
    
    def _toggle_advanced(self):
        """Affiche/masque les options avancées"""
        self.advanced_visible = not self.advanced_visible
        self.advanced_widget.setVisible(self.advanced_visible)
        if self.advanced_visible:
            self.toggle_advanced_btn.setText("⚙️ Options avancées ▲")
        else:
            self.toggle_advanced_btn.setText("⚙️ Options avancées ▼")
        
    def _on_params_changed(self):
        self._update_stacks_table()
        self.data_changed.emit()
        
    def _update_stacks_table(self):
        num_stacks = self.num_stacks_spin.value()
        self.stacks_table.setRowCount(num_stacks)
        
        for i in range(num_stacks):
            # Label de pile
            label_item = QTableWidgetItem(f"{i + 1}")
            label_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            label_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.stacks_table.setItem(i, 0, label_item)
            
            # Champ de saisie (si pas déjà présent)
            if self.stacks_table.item(i, 1) is None:
                self.stacks_table.setItem(i, 1, QTableWidgetItem(""))
    
    def _update_container_attrs(self):
        """Met à jour la table des attributs basée sur les conteneurs saisis"""
        containers = set()
        
        for i in range(self.stacks_table.rowCount()):
            item = self.stacks_table.item(i, 1)
            if item and item.text().strip():
                for val in item.text().split(','):
                    try:
                        containers.add(int(val.strip()))
                    except ValueError:
                        pass
        
        containers = sorted(containers)
        self.container_table.setRowCount(len(containers))
        
        for i, priority in enumerate(containers):
            # Priorité (lecture seule)
            priority_item = QTableWidgetItem(str(priority))
            priority_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.container_table.setItem(i, 0, priority_item)
            
            # Poids
            weight_spin = QDoubleSpinBox()
            weight_spin.setRange(1.0, 100.0)
            weight_spin.setValue(20.0)
            self.container_table.setCellWidget(i, 1, weight_spin)
            
            # Fragile
            fragile_check = QCheckBox()
            self.container_table.setCellWidget(i, 2, fragile_check)
            
            # Dangereux
            hazard_check = QCheckBox()
            self.container_table.setCellWidget(i, 3, hazard_check)
    
    def _generate_random(self):
        """Génère une configuration aléatoire avec poids différents"""
        import random
        
        num_stacks = self.num_stacks_spin.value()
        max_height = self.max_height_spin.value()
        
        total_slots = num_stacks * max_height
        num_containers = int(total_slots * 0.6)
        
        priorities = list(range(1, num_containers + 1))
        random.shuffle(priorities)
        
        stacks = [[] for _ in range(num_stacks)]
        for priority in priorities:
            stack_idx = random.randint(0, num_stacks - 1)
            attempts = 0
            while len(stacks[stack_idx]) >= max_height and attempts < num_stacks:
                stack_idx = (stack_idx + 1) % num_stacks
                attempts += 1
            if len(stacks[stack_idx]) < max_height:
                stacks[stack_idx].append(priority)
        
        # Mettre à jour la table des piles
        for i, stack in enumerate(stacks):
            item = QTableWidgetItem(','.join(map(str, stack)))
            self.stacks_table.setItem(i, 1, item)
        
        # Générer des poids aléatoires pour chaque conteneur
        self._update_container_attrs_with_random_weights()
        self.data_changed.emit()
    
    def _update_container_attrs_with_random_weights(self):
        """Met à jour la table des attributs avec des poids aléatoires"""
        import random
        
        containers = set()
        for i in range(self.stacks_table.rowCount()):
            item = self.stacks_table.item(i, 1)
            if item and item.text().strip():
                for val in item.text().split(','):
                    try:
                        containers.add(int(val.strip()))
                    except ValueError:
                        pass
        
        containers = sorted(containers)
        self.container_table.setRowCount(len(containers))
        
        # Catégories de poids: Léger (10-20), Moyen (20-40), Lourd (40-60)
        weight_categories = ['light', 'medium', 'heavy']
        
        for i, priority in enumerate(containers):
            # ID (lecture seule)
            priority_item = QTableWidgetItem(str(priority))
            priority_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.container_table.setItem(i, 0, priority_item)
            
            # Poids aléatoire selon catégorie
            category = random.choice(weight_categories)
            if category == 'light':
                weight = random.uniform(10, 20)
            elif category == 'medium':
                weight = random.uniform(20, 40)
            else:  # heavy
                weight = random.uniform(40, 60)
            
            weight_spin = QDoubleSpinBox()
            weight_spin.setRange(1.0, 100.0)
            weight_spin.setValue(round(weight, 1))
            self.container_table.setCellWidget(i, 1, weight_spin)
            
            # Fragile (10% de chance)
            fragile_check = QCheckBox()
            fragile_check.setChecked(random.random() < 0.1)
            self.container_table.setCellWidget(i, 2, fragile_check)
            
            # Dangereux (5% de chance)
            hazard_check = QCheckBox()
            hazard_check.setChecked(random.random() < 0.05)
            self.container_table.setCellWidget(i, 3, hazard_check)
    
    def _load_example(self):
        """Charge un exemple prédéfini avec poids variés"""
        # Exemple classique de CRP
        example_stacks = [
            [4, 2, 6],
            [3, 8, 1],
            [7, 5],
            [9, 10]
        ]
        
        # Poids prédéfinis pour l'exemple (variés)
        example_weights = {
            1: 15.0,   # Léger
            2: 45.0,   # Lourd
            3: 25.0,   # Moyen
            4: 55.0,   # Très lourd
            5: 12.0,   # Léger
            6: 35.0,   # Moyen
            7: 50.0,   # Lourd
            8: 18.0,   # Léger
            9: 40.0,   # Lourd
            10: 22.0   # Moyen
        }
        
        self.num_stacks_spin.setValue(len(example_stacks))
        self._update_stacks_table()
        
        for i, stack in enumerate(example_stacks):
            item = QTableWidgetItem(','.join(map(str, stack)))
            self.stacks_table.setItem(i, 1, item)
        
        # Mettre à jour avec les poids prédéfinis
        self._update_container_attrs_with_weights(example_weights)
        self.data_changed.emit()
    
    def _update_container_attrs_with_weights(self, weights_dict: dict):
        """Met à jour la table des attributs avec des poids spécifiques"""
        containers = set()
        for i in range(self.stacks_table.rowCount()):
            item = self.stacks_table.item(i, 1)
            if item and item.text().strip():
                for val in item.text().split(','):
                    try:
                        containers.add(int(val.strip()))
                    except ValueError:
                        pass
        
        containers = sorted(containers)
        self.container_table.setRowCount(len(containers))
        
        for i, priority in enumerate(containers):
            # ID (lecture seule)
            priority_item = QTableWidgetItem(str(priority))
            priority_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.container_table.setItem(i, 0, priority_item)
            
            # Poids
            weight = weights_dict.get(priority, 20.0)
            weight_spin = QDoubleSpinBox()
            weight_spin.setRange(1.0, 100.0)
            weight_spin.setValue(weight)
            self.container_table.setCellWidget(i, 1, weight_spin)
            
            # Fragile
            fragile_check = QCheckBox()
            self.container_table.setCellWidget(i, 2, fragile_check)
            
            # Dangereux
            hazard_check = QCheckBox()
            self.container_table.setCellWidget(i, 3, hazard_check)
    
    def _clear_all(self):
        """Efface toutes les données"""
        for i in range(self.stacks_table.rowCount()):
            self.stacks_table.setItem(i, 1, QTableWidgetItem(""))
        
        self.container_table.setRowCount(0)
        self.data_changed.emit()
    
    def get_instance_data(self) -> dict:
        """Récupère les données saisies"""
        stacks = []
        for i in range(self.stacks_table.rowCount()):
            item = self.stacks_table.item(i, 1)
            if item and item.text().strip():
                stack = []
                for val in item.text().split(','):
                    try:
                        stack.append(int(val.strip()))
                    except ValueError:
                        pass
                stacks.append(stack)
            else:
                stacks.append([])
        
        # Récupérer les attributs
        weights = {}
        fragile = {}
        hazardous = {}
        
        for i in range(self.container_table.rowCount()):
            priority_item = self.container_table.item(i, 0)
            if priority_item:
                priority = int(priority_item.text())
                
                weight_widget = self.container_table.cellWidget(i, 1)
                if weight_widget:
                    weights[priority] = weight_widget.value()
                
                fragile_widget = self.container_table.cellWidget(i, 2)
                if fragile_widget:
                    fragile[priority] = fragile_widget.isChecked()
                
                hazard_widget = self.container_table.cellWidget(i, 3)
                if hazard_widget:
                    hazardous[priority] = hazard_widget.isChecked()
        
        return {
            'stacks': stacks,
            'max_height': self.max_height_spin.value(),
            'weights': weights,
            'fragile': fragile,
            'hazardous': hazardous,
            'crane_cost': self.crane_cost_spin.value(),
            'fragile_penalty': self.fragile_penalty_spin.value()
        }


class SolutionDisplayWidget(QWidget):
    """Widget d'affichage de la solution"""
    
    step_changed = Signal(int)  # Signal émis quand l'étape change
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.solution = None
        self.current_step = 0
        self._setup_ui()
        
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Résumé
        self.summary_group = QGroupBox("Résumé de la Solution")
        summary_layout = QFormLayout()
        
        self.status_label = QLabel("-")
        self.relocations_label = QLabel("-")
        self.cost_label = QLabel("-")
        self.time_label = QLabel("-")
        
        summary_layout.addRow("Statut:", self.status_label)
        summary_layout.addRow("Relocalisations:", self.relocations_label)
        summary_layout.addRow("Coût total:", self.cost_label)
        summary_layout.addRow("Temps de résolution:", self.time_label)
        
        self.summary_group.setLayout(summary_layout)
        layout.addWidget(self.summary_group)
        
        # Navigation des étapes
        nav_group = QGroupBox("Navigation")
        nav_layout = QHBoxLayout()
        
        self.prev_btn = QPushButton("◀ Précédent")
        self.prev_btn.clicked.connect(self._prev_step)
        nav_layout.addWidget(self.prev_btn)
        
        self.step_label = QLabel("Étape 0/0")
        self.step_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_layout.addWidget(self.step_label)
        
        self.next_btn = QPushButton("Suivant ▶")
        self.next_btn.clicked.connect(self._next_step)
        nav_layout.addWidget(self.next_btn)
        
        self.play_btn = QPushButton("▶ Animation")
        self.play_btn.setCheckable(True)
        self.play_btn.clicked.connect(self._toggle_animation)
        nav_layout.addWidget(self.play_btn)
        
        nav_group.setLayout(nav_layout)
        layout.addWidget(nav_group)
        
        # Détail du mouvement actuel
        self.move_group = QGroupBox("Mouvement Actuel")
        move_layout = QVBoxLayout()
        
        self.move_label = QLabel("-")
        self.move_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.move_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        move_layout.addWidget(self.move_label)
        
        self.move_group.setLayout(move_layout)
        layout.addWidget(self.move_group)
        
        # Liste des mouvements
        moves_group = QGroupBox("Liste des Mouvements")
        moves_layout = QVBoxLayout()
        
        self.moves_table = QTableWidget()
        self.moves_table.setColumnCount(4)
        self.moves_table.setHorizontalHeaderLabels([
            "Étape", "Conteneur", "Action", "Détail"
        ])
        self.moves_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.moves_table.cellClicked.connect(self._on_move_clicked)
        
        moves_layout.addWidget(self.moves_table)
        moves_group.setLayout(moves_layout)
        layout.addWidget(moves_group)
        
        # Timer pour l'animation
        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self._animation_step)
        
        self._update_navigation()
    
    def set_solution(self, solution):
        """Définit la solution à afficher"""
        self.solution = solution
        self.current_step = 0
        
        # Mise à jour du résumé
        self.status_label.setText(solution.status)
        self.relocations_label.setText(str(solution.total_relocations))
        self.cost_label.setText(f"{solution.total_cost:.2f}")
        self.time_label.setText(f"{solution.solve_time:.3f} s")
        
        # Remplir la liste des mouvements
        self.moves_table.setRowCount(len(solution.moves))
        for i, move in enumerate(solution.moves):
            priority, from_stack, to_stack, move_type = move
            
            self.moves_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.moves_table.setItem(i, 1, QTableWidgetItem(f"P{priority}"))
            
            if move_type == "retrieve":
                action = "Retrait"
                detail = f"Pile {from_stack + 1} → Sortie"
            else:
                action = "Relocalisation"
                detail = f"Pile {from_stack + 1} → Pile {to_stack + 1}"
            
            self.moves_table.setItem(i, 2, QTableWidgetItem(action))
            self.moves_table.setItem(i, 3, QTableWidgetItem(detail))
        
        self._update_navigation()
        self._update_current_move()
    
    def _update_navigation(self):
        """Met à jour les boutons de navigation"""
        if self.solution is None:
            self.prev_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
            self.play_btn.setEnabled(False)
            self.step_label.setText("Étape 0/0")
            return
        
        total_steps = len(self.solution.moves)
        self.prev_btn.setEnabled(self.current_step > 0)
        self.next_btn.setEnabled(self.current_step < total_steps)
        self.play_btn.setEnabled(total_steps > 0)
        self.step_label.setText(f"Étape {self.current_step}/{total_steps}")
    
    def _update_current_move(self):
        """Met à jour l'affichage du mouvement actuel"""
        if self.solution is None or self.current_step == 0:
            self.move_label.setText("Configuration initiale")
            return
        
        if self.current_step > len(self.solution.moves):
            self.move_label.setText("Solution complète")
            return
        
        move = self.solution.moves[self.current_step - 1]
        priority, from_stack, to_stack, move_type = move
        
        if move_type == "retrieve":
            text = f"Retrait du conteneur P{priority} de la pile {from_stack + 1}"
        else:
            text = f"Déplacement de P{priority}: Pile {from_stack + 1} → Pile {to_stack + 1}"
        
        self.move_label.setText(text)
    
    def _prev_step(self):
        if self.current_step > 0:
            self.current_step -= 1
            self._update_navigation()
            self._update_current_move()
            self.step_changed.emit(self.current_step)
    
    def _next_step(self):
        if self.solution and self.current_step < len(self.solution.moves):
            self.current_step += 1
            self._update_navigation()
            self._update_current_move()
            self.step_changed.emit(self.current_step)
    
    def _toggle_animation(self, checked):
        if checked:
            self.animation_timer.start(1000)  # 1 seconde par étape
        else:
            self.animation_timer.stop()
    
    def _animation_step(self):
        if self.solution and self.current_step < len(self.solution.moves):
            self._next_step()
        else:
            self.animation_timer.stop()
            self.play_btn.setChecked(False)
    
    def _on_move_clicked(self, row, col):
        """Gère le clic sur un mouvement dans la liste"""
        self.current_step = row + 1
        self._update_navigation()
        self._update_current_move()
        self.step_changed.emit(self.current_step)
    
    def get_current_state_index(self) -> int:
        """Retourne l'index de l'état actuel"""
        return self.current_step
