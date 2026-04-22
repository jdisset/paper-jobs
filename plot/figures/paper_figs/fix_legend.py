#!/usr/bin/env python3
"""
Simple script to fix legend positioning in matplotlib plots.
This function can be called from YAML configurations.
"""

def update_legend_position(**kwargs):
    """
    Fix the legend position on a matplotlib axes object.
    Expected kwargs: ax, loc="upper left"
    """
    ax = kwargs.get('ax')
    loc = kwargs.get('loc', 'upper left')
    frameon = kwargs.get('frameon', True)
    edgecolor = kwargs.get('edgecolor', 'black')
    
    if ax is not None and hasattr(ax, 'get_legend') and ax.get_legend() is not None:
        ax.legend(loc=loc, frameon=frameon, edgecolor=edgecolor)
    
    return None  # Don't return anything to avoid plot task issues