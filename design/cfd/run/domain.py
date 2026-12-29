import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
F = __import__("os").path.dirname(__import__("os").path.abspath(__file__)).replace("\\", "/") + "/../figs/"
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.0), dpi=200, gridspec_kw={'width_ratios': [3.2, 1]})
ax = axs[0]   # side view y-z
ax.add_patch(Rectangle((-1860, -300), 2560, 600, fill=False, lw=1))
ax.add_patch(Rectangle((-1100, -110), 1150, 220, fill=False, lw=0.7, ls='--', color='tab:blue'))
ax.add_patch(Rectangle((-458, -25), 465.6, 50, color='0.35'))
ax.text(690, 0, 'velocity inlet\n0.5 m/s', ha='right', va='center', fontsize=7, rotation=90)
ax.text(-1850, 0, 'pressure outlet\n0 Pa', ha='left', va='center', fontsize=7, rotation=90)
ax.text(-420, 270, 'free-slip far field (top, bottom, side)', fontsize=7)
ax.text(-1080, 120, 'wake refinement box', fontsize=7, color='tab:blue')
ax.add_patch(FancyArrowPatch((620, 200), (400, 200), arrowstyle='->', mutation_scale=10))
for x0, x1, lab in ((7.6, 700, '692 mm (1.5 L)'), (-1860, -458, '1402 mm (3 L)')):
    ax.annotate('', (x0, -250), (x1, -250), arrowprops=dict(arrowstyle='<->', lw=0.6))
    ax.text((x0 + x1) / 2, -240, lab, ha='center', va='bottom', fontsize=7)
ax.text(-225, 35, 'hull L = 466 mm', ha='center', fontsize=7)
ax.set_xlim(-1900, 760); ax.set_ylim(-330, 330); ax.set_aspect('equal'); ax.set_xlabel('y (mm)'); ax.set_ylabel('z (mm)')
ax.set_title('side view (mid-plane)', fontsize=8)
ax = axs[1]   # end view x-z
ax.add_patch(Rectangle((0, -300), 300, 600, fill=False, lw=1))
ax.add_patch(plt.Circle((0, 0), 27.6, color='0.35'))
ax.plot([0, 0], [-300, 300], lw=2.5, color='tab:orange')
ax.text(12, -200, 'symmetry\nplane x = 0', fontsize=7, color='tab:orange')
ax.set_xlim(-40, 340); ax.set_ylim(-330, 330); ax.set_aspect('equal'); ax.set_xlabel('x (mm)')
ax.set_title('end view (half model)', fontsize=8)
fig.tight_layout(); fig.savefig(F + 'CFD-01c_domain.png')
