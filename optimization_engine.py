"""
Optimization Engine Module
USMC Class V(W) Requirements Generator - Version 3.0

Multi-objective optimization for transportation asset allocation.
Balances multiple objectives:
- Minimize total trips
- Maximize asset utilization
- Respect compatibility group constraints

Author: USMC Requirements Generator Team
Classification: UNCLASSIFIED - Distribution Statement D
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from math import ceil, floor
from dataclasses import dataclass


@dataclass
class TransportAsset:
    """Represents a transportation asset with its capabilities."""
    category: str
    type: str
    max_pallets: float
    max_weight_lbs: float
    num_available: int = 0  # Number of assets available (0 = unlimited)
    priority: int = 0  # Lower number = higher priority


@dataclass
class TransportAllocation:
    """Represents an allocation of cargo to a transport asset."""
    compatibility_group: str
    transport_category: str
    transport_type: str
    trips: int
    trips_needed: int  # Original trips needed before asset availability adjustment
    num_assets_used: int  # Number of individual assets used for this allocation
    num_assets_available: int  # Total number of assets available (0 = unlimited)
    pallets_allocated: float
    weight_allocated_lbs: float
    max_pallets_per_trip: float
    max_weight_per_trip_lbs: float
    pallet_utilization_pct: float
    weight_utilization_pct: float


class OptimizationEngine:
    """
    Optimization engine for transportation allocation.

    Strategy:
    - Trip Minimization - Use largest capacity assets first to minimize total trips
    """

    def __init__(self):
        """Initialize optimization engine."""
        self.warnings = []
        self.optimization_stats = {}

    def optimize_transport_allocation(
        self,
        compatibility_rollup: pd.DataFrame,
        transport_data: pd.DataFrame,
        strategy: str = 'trips',
        trip_weight: float = 0.50,
        utilization_weight: float = 0.50,
        min_utilization_threshold: float = 0.50
    ) -> Tuple[List[TransportAllocation], Dict]:
        """
        Optimize transportation allocation to minimize total trips.

        Args:
            compatibility_rollup: DataFrame with columns:
                - Compatibility_Group
                - Group_Pallets (total pallets for this group)
                - Group_Weight_lbs (total weight for this group)
            transport_data: DataFrame with columns:
                - Transportation Category
                - Transportation Type
                - Maximum Number of Pallets
                - Weight (lbs)
            strategy: Optimization strategy (default: 'trips')
                - 'trips': Minimizes total trips (largest capacity first)
            trip_weight: Reserved for future use (legacy parameter)
            utilization_weight: Reserved for future use (legacy parameter)
            min_utilization_threshold: Minimum utilization to consider an allocation

        Returns:
            Tuple of (allocations, statistics)
            - allocations: List of TransportAllocation objects
            - statistics: Dict with optimization metrics
        """
        self.warnings = []

        # Validate inputs
        if compatibility_rollup is None or compatibility_rollup.empty:
            self.warnings.append("No compatibility rollup data provided")
            return [], {}

        if transport_data is None or transport_data.empty:
            self.warnings.append("No transport data provided")
            return [], {}

        # Parse transport assets
        transport_assets = self._parse_transport_assets(transport_data)

        if not transport_assets:
            self.warnings.append("No valid transport assets found")
            return [], {}

        # Use trip minimization strategy (only strategy available)
        allocations = self._optimize_by_trips(
            compatibility_rollup, transport_assets, min_utilization_threshold
        )

        # Calculate statistics
        stats = self._calculate_statistics(allocations, compatibility_rollup)

        return allocations, stats

    def _parse_transport_assets(self, transport_data: pd.DataFrame) -> List[TransportAsset]:
        """Parse transport data into TransportAsset objects."""
        assets = []

        for idx, row in transport_data.iterrows():
            category = row.get('Transportation Category', 'Unknown')
            trans_type = row.get('Transportation Type', 'Unknown')
            max_pallets = row.get('Maximum Number of Pallets', 0)
            max_weight = row.get('Weight (lbs)', 0)
            num_available = row.get('Number of Assets Available', 0)

            # Skip if invalid
            if pd.isna(max_pallets) or max_pallets <= 0:
                continue
            if pd.isna(max_weight) or max_weight <= 0:
                continue

            # Assign priority based on category
            priority = self._get_category_priority(category)

            # Convert num_available to int, default to 0 (unlimited) if NaN
            num_available_int = int(num_available) if pd.notna(num_available) else 0

            assets.append(TransportAsset(
                category=str(category).strip(),
                type=str(trans_type).strip(),
                max_pallets=float(max_pallets),
                max_weight_lbs=float(max_weight),
                num_available=num_available_int,
                priority=priority
            ))

        return assets

    def _get_category_priority(self, category: str) -> int:
        """Assign priority to transport categories (lower = higher priority)."""
        priority_map = {
            'Heavy Ground Lift': 1,
            'Medium Ground Lift': 2,
            'Light Ground Lift': 3,
            '463L Pallets': 4,
            'Light Air Lift': 5
        }
        return priority_map.get(category, 99)

    def _optimize_by_trips(
        self,
        compatibility_rollup: pd.DataFrame,
        transport_assets: List[TransportAsset],
        min_utilization: float
    ) -> List[TransportAllocation]:
        """Optimize to minimize total trips (use largest assets first)."""
        allocations = []

        # Sort assets by capacity (descending) - prioritize largest
        sorted_assets = sorted(
            transport_assets,
            key=lambda x: (x.max_pallets * x.max_weight_lbs),
            reverse=True
        )

        # Track number of trips used per asset type (for availability constraints)
        asset_usage = {}  # Key: (category, type), Value: trips allocated

        for _, group_row in compatibility_rollup.iterrows():
            comp_group = group_row['Compatibility_Group']
            required_pallets = float(group_row['Group_Pallets'])
            required_weight = float(group_row['Group_Weight_lbs'])

            if required_pallets <= 0 and required_weight <= 0:
                continue

            # Allocate using largest capacity assets first
            group_allocations = self._greedy_allocate(
                comp_group, required_pallets, required_weight,
                sorted_assets, min_utilization, asset_usage
            )

            allocations.extend(group_allocations)

        return allocations

    def _optimize_balanced_utilization(
        self,
        compatibility_rollup: pd.DataFrame,
        transport_assets: List[TransportAsset],
        min_utilization: float
    ) -> List[TransportAllocation]:
        """Optimize to maximize average utilization across all assets."""
        allocations = []

        for _, group_row in compatibility_rollup.iterrows():
            comp_group = group_row['Compatibility_Group']
            required_pallets = float(group_row['Group_Pallets'])
            required_weight = float(group_row['Group_Weight_lbs'])

            if required_pallets <= 0 and required_weight <= 0:
                continue

            # Find best-fit asset (highest utilization without waste)
            group_allocations = self._best_fit_allocate(
                comp_group, required_pallets, required_weight,
                transport_assets, min_utilization
            )

            allocations.extend(group_allocations)

        return allocations

    def _optimize_hybrid(
        self,
        compatibility_rollup: pd.DataFrame,
        transport_assets: List[TransportAsset],
        trip_weight: float,
        utilization_weight: float,
        min_utilization: float
    ) -> List[TransportAllocation]:
        """
        Hybrid optimization balancing trips and utilization.
        Uses weighted scoring to select best asset for each allocation.
        """
        allocations = []

        for _, group_row in compatibility_rollup.iterrows():
            comp_group = group_row['Compatibility_Group']
            required_pallets = float(group_row['Group_Pallets'])
            required_weight = float(group_row['Group_Weight_lbs'])

            if required_pallets <= 0 and required_weight <= 0:
                continue

            remaining_pallets = required_pallets
            remaining_weight = required_weight

            # Iteratively allocate using weighted scoring
            while remaining_pallets > 0.01 or remaining_weight > 0.01:
                best_asset, best_score = None, -float('inf')
                best_allocation = None

                for asset in transport_assets:
                    # Calculate trips needed for this asset
                    trips_by_pallets = ceil(remaining_pallets / asset.max_pallets) if asset.max_pallets > 0 else float('inf')
                    trips_by_weight = ceil(remaining_weight / asset.max_weight_lbs) if asset.max_weight_lbs > 0 else float('inf')
                    trips = max(trips_by_pallets, trips_by_weight)

                    if trips == float('inf') or trips <= 0:
                        continue

                    # Calculate allocations
                    pallets_allocated = min(remaining_pallets, trips * asset.max_pallets)
                    weight_allocated = min(remaining_weight, trips * asset.max_weight_lbs)

                    # Calculate utilization
                    pallet_util = (pallets_allocated / (trips * asset.max_pallets)) if asset.max_pallets > 0 else 0
                    weight_util = (weight_allocated / (trips * asset.max_weight_lbs)) if asset.max_weight_lbs > 0 else 0
                    avg_util = (pallet_util + weight_util) / 2.0

                    # Skip if below minimum utilization threshold
                    if avg_util < min_utilization:
                        continue

                    # Calculate weighted score (normalize each component 0-1)
                    # Trip score: fewer trips = higher score
                    max_trips = 100  # Normalize assuming max 100 trips
                    trip_score = 1.0 - min(trips / max_trips, 1.0)

                    # Utilization score: higher utilization = higher score
                    utilization_score = avg_util

                    # Weighted combined score (2-objective system)
                    combined_score = (
                        trip_weight * trip_score +
                        utilization_weight * utilization_score
                    )

                    # Track best asset
                    if combined_score > best_score:
                        best_score = combined_score
                        best_asset = asset
                        best_allocation = (trips, pallets_allocated, weight_allocated, pallet_util, weight_util)

                # If no valid asset found, break
                if best_asset is None or best_allocation is None:
                    if remaining_pallets > 0.01 or remaining_weight > 0.01:
                        self.warnings.append(
                            f"Could not fully allocate {comp_group}: "
                            f"{remaining_pallets:.2f} pallets, {remaining_weight:.0f} lbs remaining"
                        )
                    break

                # Create allocation
                trips, pallets_alloc, weight_alloc, pallet_util, weight_util = best_allocation
                # For hybrid/balanced: assume unlimited assets (1 per trip)
                num_assets_used = trips

                allocations.append(TransportAllocation(
                    compatibility_group=comp_group,
                    transport_category=best_asset.category,
                    transport_type=best_asset.type,
                    trips=trips,
                    trips_needed=trips,
                    num_assets_used=num_assets_used,
                    num_assets_available=best_asset.num_available,
                    pallets_allocated=pallets_alloc,
                    weight_allocated_lbs=weight_alloc,
                    max_pallets_per_trip=best_asset.max_pallets,
                    max_weight_per_trip_lbs=best_asset.max_weight_lbs,
                    pallet_utilization_pct=pallet_util * 100,
                    weight_utilization_pct=weight_util * 100
                ))

                # Update remaining requirements
                remaining_pallets -= pallets_alloc
                remaining_weight -= weight_alloc

        return allocations

    def _greedy_allocate(
        self,
        comp_group: str,
        required_pallets: float,
        required_weight: float,
        sorted_assets: List[TransportAsset],
        min_utilization: float,
        asset_usage: dict
    ) -> List[TransportAllocation]:
        """Greedy allocation using pre-sorted asset list with availability constraints."""
        allocations = []
        remaining_pallets = required_pallets
        remaining_weight = required_weight

        for asset in sorted_assets:
            if remaining_pallets <= 0 and remaining_weight <= 0:
                break

            # Calculate trips needed (without asset constraints)
            trips_by_pallets = ceil(remaining_pallets / asset.max_pallets) if asset.max_pallets > 0 else float('inf')
            trips_by_weight = ceil(remaining_weight / asset.max_weight_lbs) if asset.max_weight_lbs > 0 else float('inf')
            trips_needed = max(trips_by_pallets, trips_by_weight)

            if trips_needed == float('inf') or trips_needed <= 0:
                continue

            # Check asset availability constraint
            asset_key = (asset.category, asset.type)
            current_assets_used = asset_usage.get(asset_key, 0)

            # Determine how many assets we can use
            if asset.num_available > 0:
                if current_assets_used >= asset.num_available:
                    # All assets of this type are already allocated, skip
                    continue

                # Calculate available assets for this allocation
                available_assets = asset.num_available - current_assets_used
                num_assets_used = min(trips_needed, available_assets)

                # Total trips = num_assets * trips_per_asset
                # If we need 10 trips but only have 3 assets, each asset makes ceil(10/3) = 4 trips
                # Total trips = 3 * 4 = 12 (allocates more than needed, we'll cap pallets/weight)
                trips_per_asset = ceil(trips_needed / num_assets_used)
                trips = num_assets_used * trips_per_asset
            else:
                # Unlimited assets: assume 1 trip per asset needed
                trips = trips_needed
                num_assets_used = trips_needed

            # Calculate allocations (capped at remaining requirements)
            pallets_allocated = min(remaining_pallets, trips * asset.max_pallets)
            weight_allocated = min(remaining_weight, trips * asset.max_weight_lbs)

            # Calculate utilization
            pallet_util = (pallets_allocated / (trips * asset.max_pallets)) if asset.max_pallets > 0 else 0
            weight_util = (weight_allocated / (trips * asset.max_weight_lbs)) if asset.max_weight_lbs > 0 else 0
            avg_util = (pallet_util + weight_util) / 2.0

            # Skip if below minimum utilization
            if avg_util < min_utilization:
                continue

            # num_assets_used was already calculated above during trip calculation

            # Create allocation
            allocations.append(TransportAllocation(
                compatibility_group=comp_group,
                transport_category=asset.category,
                transport_type=asset.type,
                trips=trips,
                trips_needed=trips_needed,
                num_assets_used=num_assets_used,
                num_assets_available=asset.num_available,
                pallets_allocated=pallets_allocated,
                weight_allocated_lbs=weight_allocated,
                max_pallets_per_trip=asset.max_pallets,
                max_weight_per_trip_lbs=asset.max_weight_lbs,
                pallet_utilization_pct=pallet_util * 100,
                weight_utilization_pct=weight_util * 100
            ))

            # Update asset usage (track number of assets used, not trips)
            asset_usage[asset_key] = asset_usage.get(asset_key, 0) + num_assets_used

            remaining_pallets -= pallets_allocated
            remaining_weight -= weight_allocated

        # Warn if allocation incomplete
        if remaining_pallets > 0.01 or remaining_weight > 0.01:
            self.warnings.append(
                f"Could not fully allocate {comp_group}: "
                f"{remaining_pallets:.2f} pallets, {remaining_weight:.0f} lbs remaining. "
                f"This may be due to asset availability constraints."
            )

        return allocations

    def _best_fit_allocate(
        self,
        comp_group: str,
        required_pallets: float,
        required_weight: float,
        transport_assets: List[TransportAsset],
        min_utilization: float
    ) -> List[TransportAllocation]:
        """
        Best-fit allocation: find asset that minimizes wasted capacity.
        Prioritizes highest utilization.
        """
        allocations = []
        remaining_pallets = required_pallets
        remaining_weight = required_weight

        while remaining_pallets > 0.01 or remaining_weight > 0.01:
            best_asset = None
            best_utilization = 0
            best_allocation = None

            for asset in transport_assets:
                # Calculate trips needed
                trips_by_pallets = ceil(remaining_pallets / asset.max_pallets) if asset.max_pallets > 0 else float('inf')
                trips_by_weight = ceil(remaining_weight / asset.max_weight_lbs) if asset.max_weight_lbs > 0 else float('inf')
                trips = max(trips_by_pallets, trips_by_weight)

                if trips == float('inf') or trips <= 0:
                    continue

                # Calculate allocations
                pallets_allocated = min(remaining_pallets, trips * asset.max_pallets)
                weight_allocated = min(remaining_weight, trips * asset.max_weight_lbs)

                # Calculate utilization
                pallet_util = (pallets_allocated / (trips * asset.max_pallets)) if asset.max_pallets > 0 else 0
                weight_util = (weight_allocated / (trips * asset.max_weight_lbs)) if asset.max_weight_lbs > 0 else 0
                avg_util = (pallet_util + weight_util) / 2.0

                # Skip if below minimum utilization
                if avg_util < min_utilization:
                    continue

                # Select asset with highest utilization
                if avg_util > best_utilization:
                    best_utilization = avg_util
                    best_asset = asset
                    best_allocation = (trips, pallets_allocated, weight_allocated, pallet_util, weight_util)

            # If no valid asset found, break
            if best_asset is None or best_allocation is None:
                if remaining_pallets > 0.01 or remaining_weight > 0.01:
                    self.warnings.append(
                        f"Could not fully allocate {comp_group}: "
                        f"{remaining_pallets:.2f} pallets, {remaining_weight:.0f} lbs remaining"
                    )
                break

            # Create allocation
            trips, pallets_alloc, weight_alloc, pallet_util, weight_util = best_allocation
            # For best-fit: assume unlimited assets (1 per trip)
            num_assets_used = trips

            allocations.append(TransportAllocation(
                compatibility_group=comp_group,
                transport_category=best_asset.category,
                transport_type=best_asset.type,
                trips=trips,
                trips_needed=trips,
                num_assets_used=num_assets_used,
                num_assets_available=best_asset.num_available,
                pallets_allocated=pallets_alloc,
                weight_allocated_lbs=weight_alloc,
                max_pallets_per_trip=best_asset.max_pallets,
                max_weight_per_trip_lbs=best_asset.max_weight_lbs,
                pallet_utilization_pct=pallet_util * 100,
                weight_utilization_pct=weight_util * 100
            ))

            remaining_pallets -= pallets_alloc
            remaining_weight -= weight_alloc

        return allocations

    def _calculate_statistics(
        self,
        allocations: List[TransportAllocation],
        compatibility_rollup: pd.DataFrame
    ) -> Dict:
        """Calculate optimization statistics."""
        if not allocations:
            return {
                'total_trips': 0,
                'avg_pallet_utilization': 0.0,
                'avg_weight_utilization': 0.0,
                'total_pallets_allocated': 0.0,
                'total_weight_allocated': 0.0,
                'total_pallets_required': compatibility_rollup['Group_Pallets'].sum(),
                'total_weight_required': compatibility_rollup['Group_Weight_lbs'].sum(),
                'allocation_completeness': 0.0,
                'unique_asset_types': 0
            }

        total_trips = sum(a.trips for a in allocations)
        avg_pallet_util = np.mean([a.pallet_utilization_pct for a in allocations])
        avg_weight_util = np.mean([a.weight_utilization_pct for a in allocations])
        total_pallets_allocated = sum(a.pallets_allocated for a in allocations)
        total_weight_allocated = sum(a.weight_allocated_lbs for a in allocations)

        total_pallets_required = compatibility_rollup['Group_Pallets'].sum()
        total_weight_required = compatibility_rollup['Group_Weight_lbs'].sum()

        pallet_completeness = (total_pallets_allocated / total_pallets_required * 100) if total_pallets_required > 0 else 100
        weight_completeness = (total_weight_allocated / total_weight_required * 100) if total_weight_required > 0 else 100
        allocation_completeness = min(pallet_completeness, weight_completeness)

        unique_asset_types = len(set((a.transport_category, a.transport_type) for a in allocations))

        return {
            'total_trips': total_trips,
            'avg_pallet_utilization': avg_pallet_util,
            'avg_weight_utilization': avg_weight_util,
            'total_pallets_allocated': total_pallets_allocated,
            'total_weight_allocated': total_weight_allocated,
            'total_pallets_required': total_pallets_required,
            'total_weight_required': total_weight_required,
            'allocation_completeness': allocation_completeness,
            'unique_asset_types': unique_asset_types
        }

    def allocations_to_dataframe(self, allocations: List[TransportAllocation]) -> pd.DataFrame:
        """Convert list of TransportAllocation objects to DataFrame."""
        if not allocations:
            return pd.DataFrame()

        data = []
        for alloc in allocations:
            # Calculate trips per asset (average trips each individual asset makes)
            trips_per_asset = alloc.trips / alloc.num_assets_used if alloc.num_assets_used > 0 else alloc.trips

            # Calculate required movements (how many times we deploy the AVAILABLE assets)
            # Use trips_needed (original requirement) divided by num_assets_available
            # If num_assets_available > 0: movements = ceil(trips_needed / num_assets_available)
            # If num_assets_available = 0 (unlimited): movements = 1 (one deployment of unlimited assets)
            if alloc.num_assets_available > 0:
                required_movements = ceil(alloc.trips_needed / alloc.num_assets_available)
            else:
                # Unlimited assets: one movement of however many assets needed
                required_movements = 1

            data.append({
                'Compatibility Group': alloc.compatibility_group,
                'Transportation Category': alloc.transport_category,
                'Transportation Type': alloc.transport_type,
                'Total Trips': alloc.trips,
                'Trips Per Asset': trips_per_asset,
                'Required Movement(s)': required_movements,
                'Pallets Allocated': alloc.pallets_allocated,
                'Weight Allocated (lbs)': alloc.weight_allocated_lbs,
                'Max Pallets/Trip': alloc.max_pallets_per_trip,
                'Max Weight/Trip (lbs)': alloc.max_weight_per_trip_lbs,
                'Pallet Utilization (%)': alloc.pallet_utilization_pct,
                'Weight Utilization (%)': alloc.weight_utilization_pct
            })

        return pd.DataFrame(data)

    def get_summary_by_compatibility_group(self, allocations: List[TransportAllocation]) -> pd.DataFrame:
        """
        Generate summary statistics grouped by compatibility group.

        Args:
            allocations: List of TransportAllocation objects

        Returns:
            DataFrame with columns:
            - Compatibility Group
            - Total Trips
            - Required Movement(s)
            - Total Pallets
            - Total Weight (lbs)
            - Avg Pallet Utilization (%)
            - Avg Weight Utilization (%)
            - Asset Types Used
        """
        if not allocations:
            return pd.DataFrame()

        # Group by compatibility group
        groups = {}
        for alloc in allocations:
            group = alloc.compatibility_group
            if group not in groups:
                groups[group] = {
                    'trips': 0,
                    'required_movements': 0,
                    'pallets': 0.0,
                    'weight': 0.0,
                    'pallet_utils': [],
                    'weight_utils': [],
                    'asset_types': set()
                }

            # Calculate required movements for this specific allocation
            if alloc.num_assets_available > 0:
                alloc_movements = ceil(alloc.trips_needed / alloc.num_assets_available)
            else:
                alloc_movements = 1  # Unlimited assets

            groups[group]['trips'] += alloc.trips
            groups[group]['required_movements'] += alloc_movements
            groups[group]['pallets'] += alloc.pallets_allocated
            groups[group]['weight'] += alloc.weight_allocated_lbs
            groups[group]['pallet_utils'].append(alloc.pallet_utilization_pct)
            groups[group]['weight_utils'].append(alloc.weight_utilization_pct)
            groups[group]['asset_types'].add(alloc.transport_type)

        # Build summary dataframe
        summary_data = []
        for group, stats in groups.items():
            required_movements = stats['required_movements']

            summary_data.append({
                'Compatibility Group': group,
                'Total Trips': stats['trips'],
                'Required Movement(s)': required_movements,
                'Total Pallets': stats['pallets'],
                'Total Weight (lbs)': stats['weight'],
                'Avg Pallet Utilization (%)': np.mean(stats['pallet_utils']) if stats['pallet_utils'] else 0.0,
                'Avg Weight Utilization (%)': np.mean(stats['weight_utils']) if stats['weight_utils'] else 0.0,
                'Asset Types Used': len(stats['asset_types'])
            })

        df = pd.DataFrame(summary_data)

        # Sort by compatibility group
        df = df.sort_values('Compatibility Group').reset_index(drop=True)

        return df

    def get_summary_by_transport_category(self, allocations: List[TransportAllocation]) -> pd.DataFrame:
        """
        Generate summary statistics grouped by transportation category.

        Args:
            allocations: List of TransportAllocation objects

        Returns:
            DataFrame with columns:
            - Transportation Category
            - Total Trips
            - Required Movement(s)
            - Total Pallets
            - Total Weight (lbs)
            - Avg Pallet Utilization (%)
            - Avg Weight Utilization (%)
            - Compatibility Groups Served
        """
        if not allocations:
            return pd.DataFrame()

        # Group by transportation category
        categories = {}
        for alloc in allocations:
            category = alloc.transport_category
            if category not in categories:
                categories[category] = {
                    'trips': 0,
                    'required_movements': 0,
                    'pallets': 0.0,
                    'weight': 0.0,
                    'pallet_utils': [],
                    'weight_utils': [],
                    'compat_groups': set()
                }

            # Calculate required movements for this specific allocation
            if alloc.num_assets_available > 0:
                alloc_movements = ceil(alloc.trips_needed / alloc.num_assets_available)
            else:
                alloc_movements = 1  # Unlimited assets

            categories[category]['trips'] += alloc.trips
            categories[category]['required_movements'] += alloc_movements
            categories[category]['pallets'] += alloc.pallets_allocated
            categories[category]['weight'] += alloc.weight_allocated_lbs
            categories[category]['pallet_utils'].append(alloc.pallet_utilization_pct)
            categories[category]['weight_utils'].append(alloc.weight_utilization_pct)
            categories[category]['compat_groups'].add(alloc.compatibility_group)

        # Build summary dataframe
        summary_data = []
        for category, stats in categories.items():
            summary_data.append({
                'Transportation Category': category,
                'Total Trips': stats['trips'],
                'Required Movement(s)': stats['required_movements'],
                'Total Pallets': stats['pallets'],
                'Total Weight (lbs)': stats['weight'],
                'Avg Pallet Utilization (%)': np.mean(stats['pallet_utils']) if stats['pallet_utils'] else 0.0,
                'Avg Weight Utilization (%)': np.mean(stats['weight_utils']) if stats['weight_utils'] else 0.0,
                'Compatibility Groups Served': len(stats['compat_groups'])
            })

        df = pd.DataFrame(summary_data)

        # Sort by total trips (descending) to show most-used categories first
        df = df.sort_values('Total Trips', ascending=False).reset_index(drop=True)

        return df

    def get_allocation_matrix(self, allocations: List[TransportAllocation]) -> pd.DataFrame:
        """
        Generate a matrix showing trips by compatibility group and transportation category.

        Args:
            allocations: List of TransportAllocation objects

        Returns:
            DataFrame with compatibility groups as rows, transport categories as columns,
            and trip counts as values. Includes row and column totals.
        """
        if not allocations:
            return pd.DataFrame()

        # Get unique groups and categories
        compat_groups = sorted(set(a.compatibility_group for a in allocations))
        transport_cats = sorted(set(a.transport_category for a in allocations))

        # Build matrix
        matrix = {}
        for group in compat_groups:
            matrix[group] = {cat: 0 for cat in transport_cats}

        # Fill matrix with trip counts
        for alloc in allocations:
            matrix[alloc.compatibility_group][alloc.transport_category] += alloc.trips

        # Convert to DataFrame
        df = pd.DataFrame(matrix).T

        # Add column totals
        df.loc['TOTAL'] = df.sum()

        # Add row totals
        df['TOTAL'] = df.sum(axis=1)

        # Reset index to make compatibility group a column
        df = df.reset_index()
        df = df.rename(columns={'index': 'Compatibility Group'})

        return df
