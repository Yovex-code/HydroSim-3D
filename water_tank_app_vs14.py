import sys, math
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QWidget,
    QPushButton, QLabel, QHBoxLayout
)
from PyQt5.QtCore import Qt, QTimer, QRectF
from PyQt5.QtGui import QPainter, QPen, QColor
from pyqtgraph.opengl import GLViewWidget, MeshData, GLMeshItem


# ---------------------------------------------------------
#   ویجت عقربه (Gauge)
# ---------------------------------------------------------
class GaugeWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.percent = 0
        self.mass = 0.0
        self.setMinimumWidth(160)
        self.setMinimumHeight(160)

    def setValues(self, p, mass):
        self.percent = max(0, min(100, int(round(p))))
        self.mass = mass
        self.update()

    def paintEvent(self, event):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2
        radius = min(w, h) // 2 - 10

        qp.setPen(Qt.NoPen)
        qp.setBrush(QColor(30, 30, 30, 200))
        qp.drawEllipse(cx - radius, cy - radius, radius*2, radius*2)

        qp.setPen(QPen(QColor(200, 200, 200), 3))
        qp.drawEllipse(cx - radius, cy - radius, radius*2, radius*2)

        for i in range(0, 101, 5):
            ang = -90 + i * 3.6  
            rad = math.radians(ang)
            x1 = cx + math.cos(rad) * (radius - 6)
            y1 = cy + math.sin(rad) * (radius - 6)
            x2 = cx + math.cos(rad) * (radius - 18)
            y2 = cy + math.sin(rad) * (radius - 18)
            penw = 3 if i % 25 == 0 else 1
            qp.setPen(QPen(QColor(180, 180, 180), penw))
            qp.drawLine(int(x1), int(y1), int(x2), int(y2))

        angle = -90 + (self.percent * 3.6)
        rad = math.radians(angle)
        x2 = cx + math.cos(rad) * (radius - 24)
        y2 = cy + math.sin(rad) * (radius - 24)

        qp.setPen(QPen(QColor(255, 80, 60), 5))
        qp.drawLine(cx, cy, int(x2), int(y2))

        qp.setBrush(QColor(20, 20, 20))
        qp.setPen(Qt.NoPen)
        qp.drawEllipse(cx - 8, cy - 8, 16, 16)

        qp.setPen(QColor(255, 255, 255))
        qp.setFont(self.font())
        # نمایش جرم با جداکننده هزارگان برای اعداد بزرگ
        qp.drawText(QRectF(0, cy + radius*0.2, w, 40), Qt.AlignCenter, f"{self.mass:,.0f} kg")
        qp.end()


# ---------------------------------------------------------
#   برنامه اصلی مخزن آب
# ---------------------------------------------------------
class WaterTankApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Giant Blue Glass Tank")
        self.setGeometry(160, 80, 900, 700)

        # بازگشت به ابعاد اولیه (بزرگ)
        self.tank_height = 10.0   
        self.tank_radius = 3.0   
        self.water_height = 0.0

        self.timer = QTimer()
        self.timer.timeout.connect(self._continuous_step)
        self.cont_action = None

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout()
        central.setLayout(main_layout)

        self.view = GLViewWidget()
        # تنظیم فاصله دوربین برای ابعاد بزرگ
        self.view.opts['distance'] = 22 
        self.view.setBackgroundColor((12, 12, 18))
        main_layout.addWidget(self.view, stretch=1)

        control = QWidget()
        control_layout = QVBoxLayout()
        control.setLayout(control_layout)
        control.setFixedWidth(240)
        main_layout.addWidget(control)

        self.mass_label = QLabel("0 kg")
        self.mass_label.setAlignment(Qt.AlignCenter)
        self.mass_label.setStyleSheet(
            "font-size: 13px; color: white; background-color: rgba(30,30,30,0.6); padding:6px; border-radius:6px;"
        )
        control_layout.addWidget(self.mass_label)

        self.gauge = GaugeWidget()
        control_layout.addWidget(self.gauge)

        self.btn_up = QPushButton("🔼 افزایش (۵%)")
        self.btn_down = QPushButton("🔽 کاهش (۵%)")
        control_layout.addWidget(self.btn_up)
        control_layout.addWidget(self.btn_down)

        self.btn_up.clicked.connect(lambda: self.step_percent(5))
        self.btn_down.clicked.connect(lambda: self.step_percent(-5))
        self.btn_up.pressed.connect(lambda: self.start_continuous("up"))
        self.btn_up.released.connect(self.stop_continuous)
        self.btn_down.pressed.connect(lambda: self.start_continuous("down"))
        self.btn_down.released.connect(self.stop_continuous)

        control_layout.addStretch()

        self._create_tank_shell()
        self._create_tank_bottom()
        self._create_water_mesh()
        self._update_display()

    def _create_tank_shell(self):
        rows, cols = 100, 100
        md = MeshData.cylinder(rows=rows, cols=cols,
                               radius=[self.tank_radius, self.tank_radius],
                               length=self.tank_height)
        
        # بدنه شیشه‌ای آبی
        self.tank_shell = GLMeshItem(meshdata=md, smooth=True,
                                     color=(0.6, 0.8, 1.0, 0.12), 
                                     shader='shaded',
                                     glOptions='additive') 
        self.tank_shell.translate(0, 0, -self.tank_height/2)
        self.view.addItem(self.tank_shell)

        # بازتاب نوری کریستالی
        h_md = MeshData.cylinder(rows=100, cols=15, 
                                 radius=[self.tank_radius*1.01, self.tank_radius*1.01],
                                 length=self.tank_height)
        self.highlight = GLMeshItem(meshdata=h_md, smooth=True,
                                    color=(0.8, 0.9, 1.0, 0.2), shader='shaded',
                                    glOptions='additive')
        self.highlight.translate(0, 0, -self.tank_height/2)
        self.highlight.rotate(45, 0, 0, 1)
        self.view.addItem(self.highlight)

    def _create_tank_bottom(self):
        slices = 100
        verts = []
        faces = []
        verts.append([0,0,-self.tank_height/2])
        for i in range(slices):
            ang = 2 * math.pi * i / slices
            x = self.tank_radius * math.cos(ang)
            y = self.tank_radius * math.sin(ang)
            z = -self.tank_height/2
            verts.append([x,y,z])
        for i in range(1, slices):
            faces.append([0,i,i+1])
        faces.append([0,slices,1])

        md = MeshData(vertexes=np.array(verts), faces=np.array(faces))
        bottom = GLMeshItem(meshdata=md, smooth=True, 
                            color=(0.6, 0.8, 1.0, 0.15), 
                            shader='shaded', glOptions='additive')
        self.view.addItem(bottom)

    def _create_water_mesh(self):
        items_to_remove = ["water_mesh", "water_surface", "water_base"]
        for item in items_to_remove:
            if hasattr(self, item):
                try: self.view.removeItem(getattr(self, item))
                except: pass

        h = max(0.0, min(self.water_height, self.tank_height))
        if h <= 0: return

        # بدنه توده آب
        water_md = MeshData.cylinder(rows=60, cols=100,
                                     radius=[self.tank_radius*0.98]*2,
                                     length=h)
        self.water_mesh = GLMeshItem(meshdata=water_md, smooth=True,
                                     color=(0.0, 0.35, 0.85, 0.5), shader='shaded')
        self.water_mesh.translate(0,0,-self.tank_height/2)
        self.view.addItem(self.water_mesh)

        # کف توده آب
        slices = 100
        base_verts = []
        base_faces = []
        base_z = -self.tank_height/2
        base_verts.append([0,0,base_z])
        for i in range(slices):
            ang = 2*math.pi*i/slices
            r = self.tank_radius*0.98
            base_verts.append([r*math.cos(ang), r*math.sin(ang), base_z])
        for i in range(1, slices):
            base_faces.append([0,i,i+1])
        base_faces.append([0,slices,1])
        
        md_base = MeshData(vertexes=np.array(base_verts), faces=np.array(base_faces))
        self.water_base = GLMeshItem(meshdata=md_base, smooth=True, 
                                     color=(0.0, 0.25, 0.75, 0.6), shader='shaded')
        self.view.addItem(self.water_base)

        # سطح توده آب (موج‌دار)
        top_verts = []
        top_faces = []
        top_z = -self.tank_height/2 + h
        top_verts.append([0,0,top_z])
        for i in range(slices):
            ang = 2*math.pi*i/slices
            wave = (0.05)*math.sin(6*ang+(h*2)) # متناسب با ابعاد بزرگ
            r = self.tank_radius*0.98
            top_verts.append([r*math.cos(ang), r*math.sin(ang), top_z + wave])
        for i in range(1, slices):
            top_faces.append([0,i,i+1])
        top_faces.append([0,slices,1])

        md_top = MeshData(vertexes=np.array(top_verts), faces=np.array(top_faces))
        self.water_surface = GLMeshItem(meshdata=md_top, smooth=True,
                                        color=(0.1, 0.55, 1.0, 0.8), shader='shaded')
        self.view.addItem(self.water_surface)
        
        self._update_display()

    def _update_display(self):
        p = (self.water_height / self.tank_height) * 100
        volume = math.pi * (self.tank_radius**2) * self.water_height
        mass = volume * 1000
        self.mass_label.setText(f"{mass:,.0f} kg")
        self.gauge.setValues(p, mass)

    def step_percent(self, dp):
        new_p = (self.water_height / self.tank_height)*100 + dp
        new_p = max(0, min(100, new_p))
        self.water_height = (new_p/100)*self.tank_height
        self._create_water_mesh()

    def start_continuous(self, direction):
        self.cont_action = direction
        self.timer.start(100)

    def stop_continuous(self):
        self.timer.stop()
        self.cont_action = None

    def _continuous_step(self):
        if self.cont_action == "up":
            self.step_percent(1)
        elif self.cont_action == "down":
            self.step_percent(-1)

def main():
    app = QApplication(sys.argv)
    w = WaterTankApp()
    w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()