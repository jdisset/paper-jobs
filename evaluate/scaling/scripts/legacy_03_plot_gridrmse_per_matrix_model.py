from pathlib import Path
from biocomptools.toollib.modelselector import ModelSelector
from biocomptools.toollib.networkselector import iRegex, Regex
from biocomptools.toollib.models import (
    get_biocompdb_sqlite_engine,
    TrainedModel,
    Metric,
    DataSet,
    NetworkDataPair,
    DataSetNetworkDataPair,
)
from biocomptools.toollib.common import config
from sqlmodel import Session, select
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from collections import defaultdict, OrderedDict
import os

engine = get_biocompdb_sqlite_engine(config.db.sqlite.path)
session = Session(engine)

# get all matrix models
selector = ModelSelector(
    group_by=["training_dataset_hash"],
    pick_best_per_group=True,
    experiment_name="01-matrices",
    run_name=iRegex(".*all"),
)


tset_rename_dict = {
    'boundingBox1All': 'Bounding Box (32)',
    'innerBox1All': 'Inner Box (9)',
    'diagonalAll': 'Diagonal (9)',
    '3cornersAll': '3 Corners (3)',
    'single8x8All': 'Top Right Corner (1)',
    'minimalAll': 'Bottom Left Corner (1)',
}


models = selector.get_models()

model_names = [m.name for m in models]
validation_set_names = [
    "validation_Pgu_uORFmatrix",
    "validation_CasE_uORFmatrix",
    "validation_Csy4_uORFmatrix",
]


datasets = defaultdict(list)
for val_name in validation_set_names:
    dataset_stmt = select(DataSetNetworkDataPair).where(
        DataSetNetworkDataPair.dataset_name == val_name
    )
    dataset = session.exec(dataset_stmt).all()
    if dataset:
        print(f"Found {len(dataset)} networks for dataset {val_name}")
        datasets[val_name].extend(dataset)

netdata = datasets['validation_CasE_uORFmatrix']
len(netdata)

# dict[validation_set_name][model_name] -> list of grid_rmse metrics
metrics = defaultdict(lambda: defaultdict(list))

for val_name, netdata in datasets.items():
    metric_stmt = (
        select(Metric)
        .where(Metric.name == 'grid_rmse')
        .where(Metric.trained_model_name.in_(model_names))
        .where(Metric.on_network_name.in_([nd.network_name for nd in netdata]))
    )
    all_grid_rmse = session.exec(metric_stmt).all()
    for metric in all_grid_rmse:
        if metric.value is not None:
            metrics[val_name][metric.trained_model_name].append(metric.value)

# create mapping from model to training dataset name
model_to_training_set = {}
for model in models:
    training_dataset_stmt = select(DataSet).where(DataSet.hash == model.training_dataset_hash)
    training_dataset = session.exec(training_dataset_stmt).first()
    if training_dataset and training_dataset.name:
        model_to_training_set[model.name] = training_dataset.name
    else:
        model_to_training_set[model.name] = f"Dataset {model.training_dataset_hash[:8]}"

# merge metrics by training set: dict[validation_set_name][training_set_name] -> list of grid_rmse values
merged_metrics = defaultdict(lambda: defaultdict(list))
for val_name in validation_set_names:
    for model_name, rmse_values in metrics[val_name].items():
        training_set_name = model_to_training_set.get(model_name, "Unknown")
        merged_metrics[val_name][training_set_name].extend(rmse_values)

##

# - goal is to have a barplot of grid_rmse per model for each validation set
# - bars are grouped by model, with model.training_dataset_name as single x-axis label per group
# - each validation set is a separate bar in the group, with a different color (from mpl.cm.Set3)
# - each bar is the mean grid_rmse for that model on that validation set, with error bars showing the stddev
# - groups are ordered by avg grid_rmse across all validation sets

# calculate mean and std for each training set/validation set combination
mean_rmse = {}
std_rmse = {}
for val_name in validation_set_names:
    mean_rmse[val_name] = {}
    std_rmse[val_name] = {}
    for training_set_name, values in merged_metrics[val_name].items():
        if values:
            mean_rmse[val_name][training_set_name] = np.mean(values)
            std_rmse[val_name][training_set_name] = np.std(values)
        else:
            mean_rmse[val_name][training_set_name] = np.nan
            std_rmse[val_name][training_set_name] = np.nan

# calculate average grid_rmse across all validation sets for ordering
avg_rmse_per_training_set = {}
training_set_names = set()
for val_name in validation_set_names:
    training_set_names.update(mean_rmse[val_name].keys())

for training_set_name in training_set_names:
    avg_values = []
    for val_name in validation_set_names:
        if training_set_name in mean_rmse[val_name] and not np.isnan(
            mean_rmse[val_name][training_set_name]
        ):
            avg_values.append(mean_rmse[val_name][training_set_name])
    if avg_values:
        avg_rmse_per_training_set[training_set_name] = np.mean(avg_values)
    else:
        avg_rmse_per_training_set[training_set_name] = float('inf')

# sort training sets by average rmse
sorted_training_sets = sorted(training_set_names, key=lambda t: avg_rmse_per_training_set[t])

# get training dataset names for x-axis labels using the rename dictionary
training_set_labels = []
for training_set_name in sorted_training_sets:
    # use the rename dictionary if available
    label = tset_rename_dict.get(training_set_name, training_set_name)
    training_set_labels.append(label)

# create the barplot
fig, ax = plt.subplots(figsize=(7, 4.2))

# set up bar positions
n_training_sets = len(sorted_training_sets)
n_val_sets = len(validation_set_names)
bar_width = 0.25
x = np.arange(n_training_sets)

SET3_N_COLORS = 12
# colors from Set3 colormap
colors = plt.cm.Set3(np.arange(SET3_N_COLORS))[:n_val_sets]
# colors = ["#B7DBE6", "#9CF1C3", "#F7CFB1"]
# colors = ["#CBDAE0", "#76B5C5", "#2B6EA1"]

# define hatching patterns for each validation set
hatch_patterns = ['/', '\\', '|']

# create bars for each validation set
for i, val_name in enumerate(validation_set_names):
    means = []
    stds = []
    for training_set_name in sorted_training_sets:
        means.append(mean_rmse[val_name].get(training_set_name, 0))
        stds.append(std_rmse[val_name].get(training_set_name, 0))

    # replace nan with 0 for plotting
    means = [0 if np.isnan(m) else m for m in means]
    stds = [0 if np.isnan(s) else s for s in stds]

    # plot bars
    bars = ax.bar(
        x + i * bar_width,
        means,
        bar_width,
        yerr=stds,
        capsize=5,
        error_kw={'linewidth': 1.5},  # increased error bar linewidth
        label=val_name.replace('validation_', '').replace('_uORFmatrix', ''),
        color=colors[i],
        # alpha=0.8,
        edgecolor='black',
        linewidth=1.0,
    )

# customize the plot
# ax.set_xlabel('Training Dataset', fontsize=12)
ax.set_ylabel('RMSE (latent units)', fontsize=12)
# log y
ax.set_title('Model Generalization Across uORF Matrices', fontsize=14)
ax.set_xticks(x + bar_width * (n_val_sets - 1) / 2)
ax.set_xticklabels(
    training_set_labels, rotation=45, ha='center', fontsize=11
)  # increased font size
ax.legend(title='Validation Matrix', loc='upper left')
ax.grid(axis='y', alpha=0.3)
# remove top and right spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# add more y-axis padding at the top
current_ylim = ax.get_ylim()
ax.set_ylim(current_ylim[0], current_ylim[1] * 1.1)  # add 10% padding at the top

plt.tight_layout()

# save the figure
output_dir = Path("outputs/03-gridrmse_per_matrix_model")
output_dir.mkdir(parents=True, exist_ok=True)
output_path = output_dir / "gridrmse_per_matrix_model.pdf"
plt.savefig(output_path, dpi=300, bbox_inches='tight')
plt.savefig(output_path.with_suffix('.png'), dpi=300, bbox_inches='tight')

print(f"Plot saved to {output_path}")
plt.show()
