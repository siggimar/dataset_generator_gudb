import os
import json
import pickle
import data_mining
import numpy as np
import matplotlib.pyplot as plt
import snd_method_checker as m_checker


from tqdm import tqdm
from dbscan import dbscan, dbscan_sklearn
from snd_files import snd_file
from map_norway import map_norway
from gsa_extrapolator import extrapolate_xy, x_of_y_by_points




class training_set_generator():
    def __init__( self, root, save_file_path=None ):
        self.root = root
        self.save_file = save_file_path
        self.files = []
        self.fetchers = []
        self.group_idx = {}
        self.u=0


    def save_to_json( self, data, f_name ):
        
        with open( f_name, 'w' ) as f:
            f.write( json.dumps( data, indent=4 ) )


    def load_label_data( self, file_ref, method, ext ):
        label_data_path = file_ref.file_path[:-3] + ext

        template_fetcher = self.rko_fetcher if ext=='gsa' else self.prv_fetcher

        if os.path.isfile(label_data_path):
            with open( label_data_path, 'r' ) as f:
                label_data = json.load(f)

            if label_data: # has data
                self.fetchers.append( template_fetcher( self, file_ref, label_data, method ))
        else:
            if False: # some (189) files deleted as they appeared in other dataset.
                self.u+=1
                print(str(self.u).rjust(5) + ' -  file_not_found: ' + label_data_path )

    def mine_data( self, interval ):
        files_w_data = 0
        file_names = set([])
        res = {}

        for fetcher in self.fetchers:
            tmp_res = fetcher.fetch( interval, len(res) )
            res.update( tmp_res )
            if fetcher.snd.file_path not in file_names and tmp_res:
                file_names.add(fetcher.snd.file_path)
                files_w_data += 1

        print('Files with data: ' + str(files_w_data) )
        return res


    def load_data( self ):
        miner = data_mining.data_miner( root=self.root )
        snd_files = miner.target_file_extension( '.snd' )

        for i in tqdm(range(len(snd_files))):
            self.files.append( snd_file(file_path=snd_files[i]) )
            #if i>10: break
        self.save_results()


    def plot_rps( self, n=0 ):
        rps = [ f for f in self.files if len(f.soundings['rps'])>0 ]
        n = min( n, len(rps)-1 )
        rps[n].soundings['rps'][0].to_figure()


    def plot_tot( self, n=0 ):
        tot = [ f for f in self.files if len(f.soundings['tot'])>0 ]
        n = min( n, len(tot)-1 )
        tot[n].soundings['tot'][0].to_figure()


    def plot_cpt( self, n=0 ):
        tot = [ f for f in self.files if len(f.soundings['tot'])>0 ]
        n = min( n, len(tot)-1 )
        tot[n].soundings['tot'][0].to_figure()


    def parse_snd_files( self ):
        for i in tqdm(range(len(self.files))):
            #if i==200:break
            self.files[i].parse_raw_data()


    def add_lowess( self, deltas ):
        print('\n  adding lowess\n')
        for i in tqdm(range(len(self.files))):
            if isinstance( deltas, int ): deltas = [ deltas ]
            for delta in deltas:
                try:
                    self.files[i].add_lowess( delta )
                except Exception as err:
                    print( 'lowess error at: ' + self.files[i].file_path )
                    print(f"Unexpected {err=}, {type(err)=}")    


    def add_qn( self, delta ):
        print('\n  adding qn\n')
        for i in tqdm(range(len(self.files))):
            try:
                self.files[i].add_qn( delta )
            except Exception as err:
                print(  self.files[i].file_path )
                #print(f"Unexpected {err=}, {type(err)=}")


    def get_counts( self ): # count files
        self.counts = { k:0 for k in self.files[0].soundings.keys()}
        
        for snd_file in self.files:
            for key in snd_file.soundings.keys():
                self.counts[key] += max( 0,min(1,len( snd_file.soundings[key] )) ) # len( snd_file.soundings[key] )
        return self.counts


    def has_saved_data( self ):
        if self.save_file is not None:
            self.find_saves()
            if isinstance( self.save_file, list ) and os.path.isfile(self.save_file[-1]):
                return True
            elif isinstance( self.save_file, str) and os.path.isfile( self.save_file ):
                return True
        return False


    def path_components( self, full_path ):
        folder, filename = os.path.split( full_path )
        base_name, extension = os.path.splitext( filename )
        return folder, filename, base_name, extension


    def find_saves( self ):
        if not os.path.isfile( self.save_file ): return
        path_comps = list(self.path_components( self.save_file )) # ('saves', 'tsg_prv.pkl', 'tsg_prv', '.pkl')

        files = os.listdir( path_comps[0] )
        files = [ os.path.join(path_comps[0], f) for f in files ] # add directory
        
        #template = self.save_file.split('_')[0].split('.')[0]
        template = path_comps[2].rsplit('_', 1)[0] if path_comps[2].rsplit('_', 1)[-1].isdigit() else path_comps[2]

        ext = '.' + self.save_file.split('.')[1]

        files = [ f for f in files if template in f ]
        files = [ f for f in files if ext in f ]

        files.sort()

        if len(files)>1: self.save_file = files


    def save_results( self, multiple_saves=False ):
        if self.save_file is None: return

        f_name = self.save_file if isinstance( self.save_file, str ) else self.save_file[-1]

        if multiple_saves: # generates a new save_file ( if False: overwrites last )
            if '_' in f_name:
                tmp_name = f_name[::-1].replace('_','~',1)[::-1] # replaces last '_' with '~'
                basename, tmp = tmp_name.split( '~' )
                n, ext = tmp.split( '.' )
                if not n.isnumeric():
                    basename, ext = f_name.split( '.' )
                    n=0
            else:
                basename, ext = f_name.split( '.' )
                n = 0
            n = int(n) + 1

            f_name = basename + '_' + str(n) + '.' + ext

            if isinstance( self.save_file, str ):
                self.save_file = [ self.save_file, f_name ]
            else: self.save_file.append( f_name )

        with open( f_name, 'wb' ) as f:
            pickle.dump( [self.files, self.fetchers, self.group_idx], f )


    def data_from_file( self,  ):
        file_path = self.save_file if isinstance( self.save_file, str ) else self.save_file[-1]
        with open( file_path , 'rb' ) as f:
            self.files, self.fetchers, self.group_idx = pickle.load( f )


    def outside_r( self, point, zones, r ):
        for z in zones:
            if ( (z[0]-point[0])**2 + (z[1]-point[1])**2 )**0.5<r:
                return False
        return True


    def check_coordinates( self, method='tot' ):
        d_coords = {}

        crd_exclude_zone_r = 500 # meters
        crd_exclude_zones = [
            (-713831, 260650 ), # way below Norway map
            ( 375183, 6716830 ) # east of country border
        ]

        for f in self.files:
            if f.soundings[method]:
                crds = ( f.utm_coords['x'], f.utm_coords['y'] )
                if self.outside_r( crds, crd_exclude_zones, crd_exclude_zone_r ):
                    if crds not in d_coords:
                        d_coords[crds] = f
                    else:
                        pass # print(f.file_path) # shared coordinates
                else:
                    pass # print(f.file_path) # areas outside Norway

        x, y = [], []

        for crd in d_coords.keys():
            x.append(crd[0])
            y.append(crd[1])
        my_map = map_norway( detail='N1000')#,map_type='simplified' )
        my_map.add_points( x, y, s=1, c=[(1,0,0)], marker='o' )
        my_map.show()


    def prep_groups( self, eps=5000, n_pts=20, rebuild_groups=False, calc_d=False, to_figure=True ):        
        if self.group_idx and not rebuild_groups: return

        # init with 
        x, y = [], []
        for file in self.files:
            x.append( file.utm_coords['x'] )
            y.append( file.utm_coords['y'] )

        X = np.transpose( np.array([x,y]) )#[0:2000]

        #clusterer = dbscan( point_distance=eps, num_points=n_pts, min_leaf=n_pts, leave_outliers=False )
        clusterer = dbscan_sklearn(eps=eps, min_samples=n_pts) # replaced:: same result - this uses radius-kNN in C->faster!
        labels = clusterer.fit_predict(X)
        print(str(max(labels)-min(labels)) + ' groups identified')

        

        for xy, label in zip( X,labels):
            id = (xy[0], xy[1])
            self.group_idx[id] = label



        if calc_d: # calculate shortest distance
            min_dist = 999999
            for xa, la in zip(X,labels):
                for xb, lb in zip(X, labels):
                    if la==lb: continue
                    d = ( (xa[0]-xb[0])**2 + (xa[1]-xb[1])**2 )**0.5
                    min_dist = min( min_dist, d )
        
            print('closest points at d=' + str(round(min_dist,1)) + 'm')




        if to_figure: # present clustering
            my_map = map_norway( detail='N5000')#, map_type='simplified' )
            clusterer.add_clusters_to_ax( my_map.get_ax(), s_norm=10, s_core=12, group_nr_size=7 )
            my_map.get_fig().set_size_inches( 14.2, 20 )
            my_map.get_ax().set_xlim( -110000, 1140000 )
            my_map.get_ax().set_ylim( 6370000, 8010000 )
            my_map.show( fullscreen=False )




    class data_fetcher():
        def __init__( self, parent, snd_ref, label_data, method ):
            self.parent = parent
            self.snd = snd_ref
            self.label_data = label_data
            self.checker = m_checker.method_checker()
            self.method = method
            self.sounding = self.snd.soundings[self.method][0] # all snd-s had exactly 1 tot


        def fetch( self, interval, n ):
            res = {}

            if not self.checker.sounding_ok( self.sounding ): return res # logging freq ok

            if not hasattr(self.parent,'group_summary'): self.parent.group_summary = []
            if not hasattr(self.parent,'group_summary'): self.parent.group_summary = []
            if not hasattr(self.parent,'group_summary_crds'): self.parent.group_summary_crds = set()


            for d in self.label_data:
                tmp_res = {}

                depth = float( d )
                depths = self.construct_depths( depth, interval )

                if not self.depths_within_sounding_range( depths ): continue # short out to next label

                tmp_res[ 'description' ] = { 'interval':interval, 'method':self.method, 'coordinate system':'utm32', 'coordinate group':'grouping for cross validation' }
                tmp_res[ 'coordinates' ] = self.snd.utm_coords
                crd_id = (self.snd.utm_coords['x'], self.snd.utm_coords['y'])
                tmp_res[ 'coordinate group' ] = int(self.parent.group_idx[crd_id])
                

                if crd_id not in self.parent.group_summary_crds:
                    self.parent.group_summary_crds.add( crd_id )
                    self.parent.group_summary.append( tmp_res[ 'coordinate group' ] )

                tmp_res[ 'data' ] = self.construct_data( depths )
                tmp_res[ 'labels' ] = self.construct_labels( d )

                res[n] = tmp_res
                n=n+1

            return res


        def depths_within_sounding_range( self, depths ):
            min_ref, max_ref = depths[0], depths[-1] # depths around gsa
            min_data, max_data = self.sounding.data[0][0], self.sounding.data[0][-1] # sounding depths

            return (min_ref>min_data) and (max_ref<max_data) # desered data within measured range


        def construct_depths( self, d, interval ):
            # returns a standardized depth array with fixed increments ( -> equal length elements )
            base_interval = self.checker.desired_method_increment[ self.method ]
            eps = base_interval / 10

            decimals = len( str(base_interval).split('.')[1] ) # use string representation
            data_d = ( d - interval/2 )
            n_base = round( data_d/base_interval, 0 )
            n_inter = round( interval / base_interval, 0)

            d_from = round( n_base * base_interval, decimals )            
            d_to = round( d_from + n_inter*base_interval, decimals )

            return np.round(np.arange( d_from, d_to+eps, step=base_interval ), decimals=decimals)


        def construct_data( self, depths ):
            data = {}
            n_decimals = 4

            data['d'] = depths
            data['d_avg'] = np.average( depths )

            if self.method=='tot':
                data['f_dt'] = np.interp( depths, self.sounding.data[0], self.sounding.data[1] )
                data['f_dt_d_avg'] = np.round( np.interp( data['d_avg'], self.sounding.data[0], self.sounding.data[1] ), n_decimals )

                if self.sounding.lowess_data:
                    for item in self.sounding.lowess_data:
                        data['f_dt_' + item] = np.interp( depths, self.sounding.data[0], self.sounding.lowess_data[item] )
                        data['f_dt_' + item + '_d_avg'] = np.round( np.interp( data['d_avg'], self.sounding.data[0], self.sounding.lowess_data[item] ), n_decimals )

                if self.sounding.qn_data:
                    for item in self.sounding.qn_data:
                        data[ item ] = np.interp( depths, self.sounding.data[0], self.sounding.qn_data[item] )
                        data[ item + '_d_avg' ] = np.round( np.interp( data['d_avg'], self.sounding.data[0], self.sounding.qn_data[item] ), n_decimals )

                if 'f_dt_lowess_20' in data:
                    data['f_dt_res'] = data['f_dt'] - data['f_dt_lowess_20']

            for d in data:
                if isinstance(data[d], np.ndarray): data[d] = list(np.round(data[d], n_decimals))

            return data




    class rko_fetcher( data_fetcher ):
        def __init__(self, parent, snd_ref, gsa, method):
            super().__init__(parent, snd_ref, gsa, method)


        def construct_labels( self, d ):
            labels = {}

            label_keys = {
                'base class':'main_class', 'max two class':'max_2_class',
                'full class':'full result', 'frost heave class':'frost heave class',
                'coefficient of uniformity':'coefficient of uniformity',
                'coefficient of curvature':'coefficient of curvature'
            }

            for key, value in label_keys.items():
                labels[ key ] = self.label_data[d]['classification'][value]


            gsa_curve = { 'x':self.label_data[d]['x'], 'y':self.label_data[d]['y'] }
            gsa_curve['x_norm'], gsa_curve['y_norm'] = self.construct_xy_norm( self.label_data[d]['x'], self.label_data[d]['y'] )

            labels['gsa_curve'] = gsa_curve

            return labels


        def construct_xy_norm( self, x, y ):
            x_extr, y_extr = extrapolate_xy( x, y )
            if y_extr[1]==y_extr[0]: # trim start
                x_extr = x_extr[1:]
                y_extr = y_extr[1:]
            if y_extr[-2]==y_extr[-1]: # trim end
                x_extr = x_extr[:-1]
                y_extr = y_extr[:-1]

            y_norm = np.linspace( 0, 100,21 )
            x_norm = y_norm * 0

            for i, some_y in enumerate( y_norm ):

                # last matching or less in all but last element
                indices = np.where(y_extr[:-1] <= some_y)[0]
                idx_low = indices[-1]
                if len(indices) == 0 or idx_low==len(y_extr)-1: idx_low = len(y_extr) - 2
                idx_high = idx_low + 1

                x_norm[i] = x_of_y_by_points( some_y, x_extr[idx_low], y_extr[idx_low], x_extr[idx_high], y_extr[idx_high], 'log', 'lin' )
            return list(x_norm), list(y_norm)




    class prv_fetcher( data_fetcher ):
        def __init__(self, parent, snd_ref, gsa, method):
            super().__init__(parent, snd_ref, gsa, method)
        
        
        def construct_labels( self, d ):
            labels = {}

            label_keys = {
                'full class':'full result'
            }
            for key, value in label_keys.items():
                labels[ key ] = self.label_data[d]['classification'][value]

            return labels