from typing import Callable, Literal
import numpy as np
import matplotlib.pyplot as plt
import inspect
import time
from sklearn.cluster import DBSCAN
import pickle

# DBSCAN functions.  The first is a wrapper for sklearns dbscan (which is compiled in C -> faster). 
# This wrapper is used in training set generator. Tests gave same results using my- and sklearn
# implementation.

'''define custom class from the sklearn variant'''
class dbscan_sklearn( DBSCAN ):
    def __init__( self, *args, **kwargs ):
        super().__init__(*args, **kwargs)


    def fit_predict( self, X, *args, **kwargs ):
        self.X = X
        super().fit_predict(X, *args, **kwargs)
        return self.labels_


    def add_clusters_to_ax( self, ax, s_norm=6, s_core=15, group_nr_size=7 ):
        zorder_0 = 100
        pe_color = (0,0,0)
        eps_color = (1,1,1)

        if not hasattr( self, 'labels_' ): return

        # calc point color scheme
        l_min, l_max = min(self.labels_), max(self.labels_)
        l_range = (l_max-l_min)+1
        self.color_norm = plt.Normalize( l_min, l_max )
        self.c_idx = np.linspace( l_min, l_max, num=l_range).astype(int)
        np.random.seed(1234)
        np.random.shuffle(self.c_idx) # shuffles colors around ( better contrast )

        index_colors = {}

        for i, label in enumerate( self.labels_ ):            
            is_core_point = i in self.core_sample_indices_
            s=s_core if is_core_point else s_norm
            zorder=zorder_0 if is_core_point else zorder_0+1 # non-core on top of cores (larger)
            ax.plot( self.X[i][0],self.X[i][1], ms=s+1, marker='o', lw=0.1, mec=eps_color, mfc=eps_color, zorder=zorder ) # white background
            ax.plot( self.X[i][0],self.X[i][1], ms=s, marker='o', lw=0.05, mec=pe_color, mfc=self.color_by_index(label), zorder=zorder )
            if bool( group_nr_size ):
                ax.text( self.X[i][0],self.X[i][1], s=str(label), va='center', ha='center', size=group_nr_size, zorder=zorder, clip_on=True )
            index_colors[label] = self.color_by_index(label)

        #with open( 'color_table.pkl', 'wb' ) as f:
        #    pickle.dump( index_colors, f )
        


    def color_by_index( self, index, colormap_name='hsv' ): # 'viridis' ): #
        colormap = plt.get_cmap(colormap_name)
        return colormap( self.color_norm(self.c_idx[index]) ) # randomized index order


class dbscan():
    def __init__( self, point_distance=0.5, num_points=5, min_leaf=10, leave_outliers=True, verbose=False ):
        self.ref_time = time.time()
        self.verbose = verbose
        
        self.point_distance = point_distance  # eps
        self.num_points_for_core = num_points # num points within eps (incl. self!)
        self.min_leaf = min_leaf # min_size of class

        self.leave_outliers = leave_outliers # non-standard choice
        self.points = [] # list of points
        self.core_points = [] # call this core index


    def fit_predict( self, points ):
        self.add_points( points )
        self.calc_distances()
        self.id_core_points()
        self.assign_classes()
        if not self.leave_outliers: self.classes_to_unassigned_points()
        self.generate_labels()
        self.print_time('labels ')

        return self.labels


    def print_time( self, reset=True ):
        if self.verbose:
            caller = inspect.stack()[1][3] + ': '
            print( caller + str( round( time.time()-self.ref_time, 2) ) + 's' )
            if reset: self.ref_time = time.time()


    def add_points( self, points ):
        self.raw_points = points
        for point_index, raw_point in enumerate(self.raw_points):
            self.points.append( self.point( coord_list=raw_point, index=point_index) )
        self.print_time()


    def calc_distances( self ):
        n=len( self.points )
        for i in range( n-1 ):
            for j in range( i+1, n ):
                dist = self.calc_distance( i, j )
                self.points[i].add_distance( j, dist )
                self.points[j].add_distance( i, dist )
        self.print_time()


    def calc_distance( self, i, j ): # Euclidean distance
        diffs_2 = []
        for a,b in zip( self.points[i].coords, self.points[j].coords ):
            diffs_2.append( (a-b)**2 )
        return ( sum(diffs_2) )**0.5


    def id_core_points( self ):
        for p in self.points:
            num_core_points = 0
            for _, value in p.distances.items():
                if value <= self.point_distance:
                    num_core_points += 1
                    if num_core_points == self.num_points_for_core:
                        self.core_points.append( p.point_index )
                        p.core_point = True
                        break # can skip rest
        self.print_time()


    def assign_classes( self ):
        remaining_cores = self.core_points.copy() # cores to be checked
        current_class = 0

        while remaining_cores: # this will leave some cores if leaf_size<min_leaf
            connected_points = self.list_connected_points( self.points[ remaining_cores[0] ], [] )
            if len(connected_points)>=self.min_leaf:
                self.apply_class( current_class, connected_points )
                current_class += 1
            remaining_cores = [rc for rc in remaining_cores if rc not in connected_points]
        self.print_time()


    def classes_to_unassigned_points( self ):
        unassigned_cores = [ p for p in self.points if (p.core_point and p.point_class==-1) ]
        outlier_list = [ p for p in self.points if p.outlier ]

        points_to_assign = outlier_list + unassigned_cores

        for some_point in points_to_assign:
            some_point.sorted_distances = sorted( some_point.distances.items(), key=lambda x:x[1] )
            for sorted_distance in some_point.sorted_distances: # iterate smallest to largest distance
                if self.points[sorted_distance[0]].core_point and \
                           self.points[sorted_distance[0]].point_class!=-1: # first non-negative core point class
                    some_point.point_class = self.points[sorted_distance[0]].point_class
                    some_point.outlier = False # now belongs to group
                    break # next outlier...
        self.print_time()


    def apply_class( self, current_class, connected_points ):
        for p in connected_points:
            self.points[p].point_class = current_class
            self.points[p].outlier = False


    def list_connected_points( self, current_point, points_in_cue=[] ):
        neighbors = current_point.points_within_dist( self.point_distance )
        neighbors = [n for n in neighbors if n not in points_in_cue and self.points[n].point_class==-1]
        points_in_cue.extend( neighbors )

        if neighbors:
            for neighbor in neighbors:
                current_point = self.points[ neighbor ]
                if current_point.core_point:
                    self.list_connected_points( current_point, points_in_cue )
        return points_in_cue


    def generate_labels( self ):
        self.labels = [p.point_class for p in self.points]

        l_min = min(self.labels)
        l_max = max(self.labels)
        l_range = (l_max-l_min)+1
        print( 'identified ' + str(l_range) + ' groups')
        self.color_norm = plt.Normalize( l_min, l_max )
        self.c_idx = np.linspace( l_min, l_max, num=l_range).astype(int)
        np.random.seed(1234)
        np.random.shuffle(self.c_idx) # shuffles colors around ( better contrast )

        self.print_time()


    def color_by_index( self, index, colormap_name='hsv' ): # 'viridis' ): #
        colormap = plt.get_cmap(colormap_name)
        return colormap( self.color_norm(self.c_idx[index]) ) # randomized index order


    def add_clusters_to_ax( self, ax, s_norm=6, s_core=15, group_nr_size=7 ):
        zorder_0 = 100
        pe_color = (0,0,0)
        eps_color = (1,1,1)
        for p in self.points:
            s=s_core if p.core_point else s_norm
            zorder=zorder_0 if p.core_point else zorder_0+1 # non-core on top of cores (larger)
            ax.plot(p.coords[0],p.coords[1], ms=s+1, marker='o', lw=0.1, mec=eps_color, mfc=eps_color, zorder=zorder) # white background
            ax.plot(p.coords[0],p.coords[1], ms=s, marker='o', lw=0.05, mec=pe_color, mfc=self.color_by_index(p.point_class), zorder=zorder)
            if bool(group_nr_size):
                ax.text(p.coords[0],p.coords[1], s=str(p.point_class), va='center', ha='center', size=group_nr_size, zorder=zorder, clip_on=True)


    class point():
        def __init__( self, coord_list, index):
            self.coords = coord_list
            self.point_index = index

            self.distances = { index: 0 } # distances to points (dist. to self=0)
            self.core_point = False # init as non-core
            self.outlier = True # init as outlier
            self.point_class = -1 # label ( this class can assign labels to outliers )


        def add_distance( self, index, distance):
            self.distances[index] = distance


        def points_within_dist( self, dist ):
            return [k for k, v in self.distances.items() if v <= dist]