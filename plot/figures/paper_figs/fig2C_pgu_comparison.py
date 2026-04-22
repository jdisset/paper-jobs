import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.cm as cm
import matplotlib.colors as mcolors
# Define bc_blues colormap
bc_blues_colors = [
    "#f9f7f5", "#f8f6f4", "#f6f5f3", "#f5f4f2", "#f3f3f1", "#f2f2f1", "#f1f1f0", "#eff0ef",
    "#eeefee", "#eceeed", "#ebedec", "#e9ecec", "#e8ebeb", "#e6eaea", "#e5e9e9", "#e3e8e9",
    "#e2e7e8", "#e0e6e7", "#dfe5e6", "#dde4e6", "#dce3e5", "#dae2e4", "#d9e1e3", "#d7e0e3",
    "#d6dfe2", "#d4dee1", "#d3dde1", "#d1dce0", "#d0dcdf", "#cedbde", "#cddade", "#cbd9dd",
    "#cad8dc", "#c8d7dc", "#c7d6db", "#c5d5db", "#c4d4da", "#c2d3d9", "#c1d3d9", "#bfd2d8",
    "#bed1d7", "#bcd0d7", "#bacfd6", "#b9ced6", "#b7cdd5", "#b6ccd4", "#b4ccd4", "#b3cbd3",
    "#b1cad3", "#b0c9d2", "#aec8d2", "#acc7d1", "#abc7d0", "#a9c6d0", "#a8c5cf", "#a6c4cf",
    "#a4c3ce", "#a3c3ce", "#a1c2cd", "#9fc1cc", "#9ec0cc", "#9cbfcb", "#9abfcb", "#99beca",
    "#97bdca", "#95bcc9", "#94bbc9", "#92bbc8", "#90bac8", "#8eb9c7", "#8db8c7", "#8bb8c6",
    "#89b7c6", "#87b6c5", "#86b5c5", "#84b5c4", "#82b4c4", "#80b3c3", "#7eb2c3", "#7cb2c2",
    "#7ab1c2", "#78b0c2", "#77b0c1", "#75afc1", "#73aec0", "#71adc0", "#6fadbf", "#6cacbf",
    "#6aabbf", "#68aabe", "#67aabe", "#66a9be", "#65a8bd", "#64a7bd", "#63a6bd", "#62a5bc",
    "#61a4bc", "#60a3bc", "#5fa2bb", "#5ea1bb", "#5da0bb", "#5c9fbb", "#5b9eba", "#5a9dba",
    "#599cba", "#589bb9", "#579ab9", "#569ab9", "#5599b9", "#5498b8", "#5397b8", "#5296b8",
    "#5195b8", "#5094b8", "#4f93b7", "#4e92b7", "#4c91b7", "#4b90b7", "#4a8fb7", "#498eb7",
    "#488db6", "#478db6", "#468cb6", "#458bb6", "#448ab6", "#4389b6", "#4188b6", "#4087b6",
    "#3f86b5", "#3e85b5", "#3d84b5", "#3e83b4", "#3e82b3", "#3e81b3", "#3f80b2", "#3f7fb1",
    "#3f7eb1", "#3f7db0", "#3f7caf", "#407bae", "#407aae", "#4079ad", "#4078ac", "#4077ac",
    "#4076ab", "#4074aa", "#4173a9", "#4172a9", "#4171a8", "#4170a7", "#416fa7", "#416ea6",
    "#416da5", "#416ca5", "#416ba4", "#416aa4", "#4169a3", "#4168a2", "#4167a2", "#4166a1",
    "#4165a0", "#4164a0", "#41639f", "#41629f", "#41619e", "#41609d", "#415f9d", "#415e9c",
    "#415d9c", "#415c9b", "#405b9b", "#405a9a", "#405999", "#405899", "#405698", "#405598",
    "#405497", "#405397", "#405296", "#405196", "#405095", "#404f94", "#404e94", "#404d93",
    "#404c92", "#404b91", "#404a91", "#404990", "#3f488f", "#3f478e", "#3f468e", "#3f448d",
    "#3f438c", "#3f428b", "#3f418b", "#3f408a", "#3f3f89", "#3f3e89", "#3f3d88", "#3f3c87",
    "#3e3b86", "#3e3a86", "#3e3885", "#3e3784", "#3e3684", "#3e3583", "#3e3482", "#3e3382",
    "#3d3181", "#3d3080", "#3d2f80", "#3d2e7f", "#3d2d7f", "#3d2b7e", "#3d2a7d", "#3c297d",
    "#3c277c", "#3c267c", "#3c257b", "#3c237a", "#3c227a", "#3b2079", "#3b1f79", "#3b1d78",
    "#3b1c78", "#3b1a77", "#3b1876", "#3a1776", "#3a1575", "#3a1375", "#3a1074", "#3a0e74",
    "#390b73", "#390a72", "#380a70", "#37096f", "#36096d", "#35096b", "#340969", "#330967",
    "#320965", "#300863", "#2f0862", "#2e0860", "#2d085e", "#2c075c", "#2b075b", "#2a0759",
    "#290657", "#280655", "#270654", "#260552", "#250550", "#24054e", "#23044d", "#22044b"
]

# Create and register the bc_blues colormap
bc_blues_cmap = LinearSegmentedColormap.from_list('bc_blues', bc_blues_colors, N=256)

# Configuration parameters
# FIGURE_WIDTH = 10
FIGURE_WIDTH = 14
FIGURE_HEIGHT = 3
TITLE_SIZE = 16
LABEL_SIZE = 16
TEXT_SIZE = 16
BAR_WIDTH = 0.6
CBAR_WIDTH = 0.08

# Data dictionary: Pgu
# norm = mcolors.Normalize(vmin=0, vmax=32)
# data = {
#     "minimal": (0.034, 1),
#     "single8×8": (0.039, 1),
#     "threeCorners": (0.021, 3),
#     "inner4corners": (0.023, 4),
#     "diagonal": (0.021, 9),
#     "boundingBox1": (0.017, 32),
#     "innerBox1": (0.021, 8),
# }

# Data dictionary: CasE
norm = mcolors.Normalize(vmin=0, vmax=32)
data = {
    "minimal": (0.057, 1),
    "single8×8": (0.060, 1),
    "threeCorners": (0.050, 3),
    "inner4corners": (0.033, 4),
    "diagonal": (0.032, 9),
    "boundingBox1": (0.026, 32),
    "innerBox1": (0.048, 8),
}

# Data dictionary: Csy4
# norm = mcolors.Normalize(vmin=0, vmax=32)
# data = {
#     "minimal": (0.076, 1),
#     "single8×8": (0.063, 1),
#     "threeCorners": (0.079, 3),
#     "inner4corners": (0.052, 4),
#     "innerBox1": (0.048, 8),
#     "diagonal": (0.048, 9),
#     "boundingBox1": (0.034, 32),
# }

# Bar chart - sort by values in ascending order (using first value for RMSE)
sorted_items = sorted(data.items(), key=lambda x: x[1][0])
labels = [item[0] for item in sorted_items]
values = [item[1][0] for item in sorted_items]  # RMSE values
int_values = [item[1][1] for item in sorted_items]  # Integer values

# Create a colormap
cmap = bc_blues_cmap  # Use bc_blues custom colormap
bar_colors = [cmap(norm(val)) for val in int_values]

edge_color = 'black'
edge_width = 1.5

# Set figure size
fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT))

bars = ax.bar(labels, values, color=bar_colors, edgecolor=edge_color, linewidth=edge_width, width=BAR_WIDTH)
ax.set_ylabel('Overall RMSE', fontsize=LABEL_SIZE)
# ax.set_title('PGU Comparison', fontsize=TITLE_SIZE)

# Set tick label sizes
ax.tick_params(axis='both', which='major', labelsize=TEXT_SIZE)

# Remove top and right spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# Add colorbar
mappable = cm.ScalarMappable(norm=norm, cmap=cmap)
mappable.set_array(int_values)
cbar = plt.colorbar(mappable, ax=ax, fraction=CBAR_WIDTH, pad=0.04)
cbar.set_label('Training XPs in Matrix', fontsize=LABEL_SIZE)
cbar.ax.tick_params(labelsize=TEXT_SIZE)

plt.tight_layout()
plt.show()