import sys
import math
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QGroupBox, QHBoxLayout, QFormLayout
)

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap, QPalette
import matplotlib

matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

# Physical constants
e = 1.602176634e-19  # electron charge (C)
m_e = 9.10938356e-31  # electron mass (kg)
eps0 = 8.8541878128e-12  # vacuum permittivity (F/m)
mu0 = 1.2566370614e-6  # vacuum permeability (H/m)
c = 299792458  # speed of light (m/s)
hbar = 1.054571817e-34  # reduced Planck constant (J·s)


class RelativisticRadiationSim(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Relativistic Electron Radiation Simulator (Backscattered)")
        self.setGeometry(100, 100, 1200, 800)
        self.initUI()

    def initUI(self):
        # Main horizontal layout: controls on left, plot on right
        main_layout = QHBoxLayout()

        # Left panel - controls and results
        left_panel = QVBoxLayout()
        left_panel.setSpacing(10)

        # Input group box
        input_group = QGroupBox("Input Parameters")
        input_group.setFont(QFont("Arial", 11, QFont.Bold))
        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignRight)

        # Input fields with defaults for backscattered geometry
        self.energy_edit = QLineEdit("1e6")  # eV
        self.energy_edit.setStyleSheet("background-color: #f0f0f0; padding: 5px;")
        self.freq_edit = QLineEdit("1e14")  # Hz (optical)
        self.freq_edit.setStyleSheet("background-color: #f0f0f0; padding: 5px;")
        self.duration_edit = QLineEdit("1e-12")  # seconds
        self.duration_edit.setStyleSheet("background-color: #f0f0f0; padding: 5px;")
        self.intensity_edit = QLineEdit("1e16")  # W/cm²
        self.intensity_edit.setStyleSheet("background-color: #f0f0f0; padding: 5px;")
        self.collision_edit = QLineEdit("180")  # degrees (180 = head-on)
        self.collision_edit.setStyleSheet("background-color: #f0f0f0; padding: 5px;")

        form_layout.addRow("Electron energy (eV):", self.energy_edit)
        form_layout.addRow("Wave frequency (Hz):", self.freq_edit)
        form_layout.addRow("Pulse duration (s):", self.duration_edit)
        form_layout.addRow("Laser intensity (W/cm²):", self.intensity_edit)
        form_layout.addRow("Collision angle (deg):", self.collision_edit)

        input_group.setLayout(form_layout)
        left_panel.addWidget(input_group)

        # Button with styling
        self.calc_btn = QPushButton("Calculate Brilliance")
        self.calc_btn.setFont(QFont("Arial", 12, QFont.Bold))
        self.calc_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b37;
            }
        """)
        self.calc_btn.clicked.connect(self.calculate)
        left_panel.addWidget(self.calc_btn)

        # Results group box
        results_group = QGroupBox("Simulation Results")
        results_group.setFont(QFont("Arial", 11, QFont.Bold))
        results_layout = QVBoxLayout()

        # Create a styled label for results
        self.result_label = QLabel("Brilliance: ---")
        self.result_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.result_label.setStyleSheet(
            "color: #2E7D32; padding: 10px; background-color: #E8F5E9; border: 1px solid #4CAF50; border-radius: 5px;")
        results_layout.addWidget(self.result_label)

        # Additional info with better formatting
        self.additional_info = QLabel("")
        self.additional_info.setFont(QFont("Arial", 11))
        self.additional_info.setStyleSheet(
            "color: #333333; padding: 8px; background-color: #F5F5F5; border: 1px solid #DDDDDD; border-radius: 3px;")
        self.additional_info.setWordWrap(True)
        results_layout.addWidget(self.additional_info)

        # Status indicator
        self.status_label = QLabel("Status: Ready")
        self.status_label.setFont(QFont("Arial", 10))
        self.status_label.setStyleSheet("color: #666666; padding: 5px;")
        results_layout.addWidget(self.status_label)

        results_group.setLayout(results_layout)
        left_panel.addWidget(results_group)

        # Add spacer at bottom
        left_panel.addStretch()

        # Right panel - plot
        right_panel = QVBoxLayout()

        # Create matplotlib figure and canvas with better quality
        self.figure = Figure(figsize=(8, 6), dpi=120)
        self.figure.patch.set_facecolor('#F8F9FA')
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("border: 1px solid #CCCCCC; border-radius: 5px;")
        right_panel.addWidget(self.canvas)

        # Plot title
        plot_title = QLabel("Photon Flux Angular Distribution")
        plot_title.setFont(QFont("Arial", 11, QFont.Bold))
        plot_title.setAlignment(Qt.AlignCenter)
        plot_title.setStyleSheet("color: #333333; padding: 5px;")
        right_panel.addWidget(plot_title)

        # Add layouts to main layout with proper sizing
        main_layout.addLayout(left_panel, 2)  # 2:1 ratio for left:right
        main_layout.addLayout(right_panel, 3)

        self.setLayout(main_layout)

    def calculate(self):
        try:
            energy_eV = float(self.energy_edit.text())
            omega = 2 * math.pi * float(self.freq_edit.text())
            duration = float(self.duration_edit.text())
            intensity_Wcm2 = float(self.intensity_edit.text())
            collision_angle_deg = float(self.collision_edit.text())
        except ValueError:
            self.status_label.setText("Status: Input Error")
            self.status_label.setStyleSheet("color: #D32F2F; padding: 5px;")
            self.result_label.setText("Brilliance: Invalid Input")
            return

        # Convert collision angle to radians
        collision_angle = math.radians(collision_angle_deg)

        # Calculate electron velocity from energy
        gamma = energy_eV * e / (m_e * c ** 2)
        if gamma < 1.0:
            self.status_label.setText("Status: Energy Error")
            self.status_label.setStyleSheet("color: #D32F2F; padding: 5px;")
            self.result_label.setText("Brilliance: Energy too low")
            return

        beta = math.sqrt(1 - 1 / gamma ** 2)
        v = beta * c

        # Laser parameters
        intensity_SI = intensity_Wcm2 * 1e4  # Convert W/cm² to W/m²
        E0 = math.sqrt(2 * intensity_SI / (eps0 * c))
        k0 = omega / c  # wave number

        # Update status
        self.status_label.setText("Status: Calculating...")
        self.status_label.setStyleSheet("color: #1976D2; padding: 5px;")
        QApplication.processEvents()  # Update UI immediately

        # Simulation parameters
        num_cycles = 10
        T_laser = 2 * math.pi / omega
        sim_time = min(duration, num_cycles * T_laser)

        dt = T_laser / 100
        num_steps = int(sim_time / dt)
        if num_steps < 100:
            num_steps = 100
            dt = sim_time / num_steps

        # Observation angles for 2D plot
        num_theta = 180
        num_phi = 360
        theta_grid = np.linspace(0, np.pi, num_theta)
        phi_grid = np.linspace(0, 2 * np.pi, num_phi)

        # Initialize electron trajectory
        r_vals = np.zeros((num_steps, 3))
        v_vals = np.zeros((num_steps, 3))
        a_vals = np.zeros((num_steps, 3))
        t_vals = np.zeros(num_steps)

        r0 = np.array([0.0, 0.0, 0.0])
        v0 = np.array([
            v * math.sin(collision_angle),
            0.0,
            -v * math.cos(collision_angle)
        ])

        # Integrate electron motion
        for i in range(num_steps):
            t = i * dt
            t_vals[i] = t

            if i == 0:
                r_vals[i] = r0
                v_vals[i] = v0
                E_field = E0 * math.cos(omega * t)
                B_field = E0 / c * math.cos(omega * t)

                gamma_local = 1.0 / math.sqrt(1 - np.dot(v0, v0) / c ** 2)
                v_cross_B = np.cross(v0, np.array([0, B_field, 0]))
                dp_dt = e * (np.array([E_field, 0, 0]) + v_cross_B)

                v_dot_dpdt = np.dot(v0, dp_dt)
                a_vals[i] = (dp_dt - (v_dot_dpdt / c ** 2) * v0) / (gamma_local * m_e)
            else:
                z_pos = r_vals[i - 1, 2]
                phase = omega * t_vals[i - 1] - k0 * z_pos
                E_field = E0 * math.cos(phase)
                B_field = E0 / c * math.cos(phase)

                v_mid = v_vals[i - 1] + 0.5 * dt * a_vals[i - 1]
                gamma_mid = 1.0 / math.sqrt(1 - np.dot(v_mid, v_mid) / c ** 2)

                v_cross_B = np.cross(v_mid, np.array([0, B_field, 0]))
                dp_dt_mid = e * (np.array([E_field, 0, 0]) + v_cross_B)

                v_dot_dpdt_mid = np.dot(v_mid, dp_dt_mid)
                a_mid = (dp_dt_mid - (v_dot_dpdt_mid / c ** 2) * v_mid) / (gamma_mid * m_e)

                v_new = v_vals[i - 1] + dt * a_mid
                r_new = r_vals[i - 1] + dt * v_new

                z_pos_new = r_new[2]
                phase_new = omega * t - k0 * z_pos_new
                E_field_new = E0 * math.cos(phase_new)
                B_field_new = E0 / c * math.cos(phase_new)

                gamma_new = 1.0 / math.sqrt(1 - np.dot(v_new, v_new) / c ** 2)
                v_cross_B_new = np.cross(v_new, np.array([0, B_field_new, 0]))
                dp_dt_new = e * (np.array([E_field_new, 0, 0]) + v_cross_B_new)

                v_dot_dpdt_new = np.dot(v_new, dp_dt_new)
                a_new = (dp_dt_new - (v_dot_dpdt_new / c ** 2) * v_new) / (gamma_new * m_e)

                v_vals[i] = v_new
                r_vals[i] = r_new
                a_vals[i] = a_new

        # Compute radiation pattern
        flux_2d = np.zeros((num_theta, num_phi))

        start_idx = int(num_steps * 0.2)
        if start_idx >= len(v_vals):
            start_idx = 0

        beta_avg = np.mean(v_vals[start_idx:], axis=0) / c
        a_avg = np.mean(a_vals[start_idx:], axis=0) / c

        for i_theta in range(num_theta):
            for i_phi in range(num_phi):
                theta = theta_grid[i_theta]
                phi = phi_grid[i_phi]

                n_obs = np.array([
                    math.sin(theta) * math.cos(phi),
                    math.sin(theta) * math.sin(phi),
                    math.cos(theta)
                ])

                n_dot_beta = np.dot(n_obs, beta_avg)
                denominator = (1 - n_dot_beta) ** 5

                final_cross = np.cross(n_obs,
                                       np.cross((n_obs - beta_avg), a_avg))
                numerator = np.dot(final_cross, final_cross)

                prefactor_power = e ** 2 / (16 * math.pi ** 2 * eps0 * c)

                if denominator > 1e-30:
                    power_sr = prefactor_power * numerator / denominator
                else:
                    power_sr = 0.0

                photon_energy = hbar * omega
                sr_to_mrad2 = 1e-6
                mm2_factor = 1e-6

                photons_per_s_per_sr = power_sr / photon_energy
                flux_mm2_mrad2 = photons_per_s_per_sr * sr_to_mrad2 / mm2_factor
                flux_2d[i_theta, i_phi] = flux_mm2_mrad2

        # Calculate statistics
        avg_brilliance = np.mean(flux_2d)
        max_brilliance = np.max(flux_2d)
        min_brilliance = np.min(flux_2d[flux_2d > 0]) if np.any(flux_2d > 0) else 0

        # Format results with beautiful styling
        result_text = f"Brilliance: {avg_brilliance:.4e} photons/(mm²·mrad²)"
        self.result_label.setText(result_text)

        # Additional detailed information
        info_text = (
            f"━━━ Physical Parameters ━━━\n"
            f"• Lorentz factor (γ): {gamma:.2f}\n"
            f"• Electron velocity (β): {beta:.4f} c\n"
            f"• Electron energy: {energy_eV:.2e} eV\n"
            f"• Collision angle: {collision_angle_deg:.1f}°\n\n"
            f"━━━ Beam Parameters ━━━\n"
            f"• Laser frequency: {omega / (2 * np.pi):.2e} Hz\n"
            f"• Pulse duration: {duration:.2e} s\n"
            f"• Peak electric field: {E0:.2e} V/m\n\n"
            f"━━━ Brilliance Statistics ━━━\n"
            f"• Average: {avg_brilliance:.4e} photons/(mm²·mrad²)\n"
            f"• Maximum: {max_brilliance:.4e} photons/(mm²·mrad²)\n"
            f"• Minimum: {min_brilliance:.4e} photons/(mm²·mrad²)\n"
            f"• Simulation steps: {num_steps}"
        )
        self.additional_info.setText(info_text)

        # Update status
        self.status_label.setText("Status: Calculation Complete ✓")
        self.status_label.setStyleSheet("color: #2E7D32; padding: 5px;")

        # Create the plot
        self.plot_radiation_pattern(theta_grid, phi_grid, flux_2d, avg_brilliance, max_brilliance)

    def plot_radiation_pattern(self, theta_grid, phi_grid, flux_2d, avg_brilliance, max_brilliance):
        """Create and display the radiation pattern as a color plot"""
        self.figure.clear()

        # Create 2D color plot with enhanced styling
        ax = self.figure.add_subplot(111)
        ax.set_facecolor('#F8F9FA')

        extent = [0, 360, 0, 180]

        # Use log normalization with clipping for better visualization
        vmin = np.max([np.min(flux_2d[flux_2d > 0]) * 0.1, 1e-10]) if np.any(flux_2d > 0) else 1e-10
        vmax = np.max(flux_2d)

        im = ax.imshow(flux_2d, extent=extent, origin='lower',
                       aspect='auto', cmap='jet',
                       norm=plt.matplotlib.colors.LogNorm(vmin=vmin, vmax=vmax))

        # Enhanced labels and title
        ax.set_xlabel("Azimuthal Angle φ [deg]", fontsize=11, fontweight='bold')
        ax.set_ylabel("Polar Angle θ [deg]", fontsize=11, fontweight='bold')
        ax.set_title("Photon Flux Angular Distribution\n[photons/(mm²·mrad²)]",
                     fontsize=12, fontweight='bold', pad=15)

        # Add statistics box on plot
        textstr = f'Peak: {max_brilliance:.2e}\nAverage: {avg_brilliance:.2e}'
        props = dict(boxstyle='round,pad=0.5', facecolor='wheat', alpha=0.8)
        ax.text(0.95, 0.95, textstr, transform=ax.transAxes, fontsize=9,
                verticalalignment='top', horizontalalignment='right',
                bbox=props)

        # Enhanced colorbar
        cbar = self.figure.colorbar(im, ax=ax, orientation='vertical', pad=0.02)
        cbar.set_label("Photons/(mm²·mrad²)", fontsize=11, fontweight='bold')
        cbar.ax.tick_params(labelsize=9)

        # Grid
        ax.grid(True, alpha=0.2, linestyle='--')

        # Tick labels
        ax.set_xticks(np.linspace(0, 360, 7))
        ax.set_yticks(np.linspace(0, 180, 7))

        self.figure.tight_layout()
        self.canvas.draw()


def main():
    app = QApplication(sys.argv)
    window = RelativisticRadiationSim()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()