import os
import data_mining # finds and organizes files
import time
import numpy as np
from tqdm import tqdm

from curve_manager import curve_mgr # used to check for duplicates

# for the specific file types
from rko_files import rko_file
from prv_files import prv_file

from training_set_generator import training_set_generator # puts it together


# main script, starting processes leading to final output
# lines in [ if __name__ == '__main__': ] altered to fit a given task during use


def link_and_copy_data( from_folder, to_folder='gsa_dataset', ext='.rko', saves_folder='' ):
    ''' find rko files and matched soundings/PRV files and CPT files.
    copy all files to folder to_folder'''

    print( 'building folder: \'' + to_folder + '\'')

    miner = data_mining.data_miner( root=from_folder, file_type=ext, saves_folder=saves_folder )
    if miner.save_available:
        miner.load_saved_result()
    else:
        miner.target_file_extension( ext )
        miner.look_for_soundings()
        if saves_folder!='': miner.save_results()

    if not miner.matching_files_exist(): # should not happen
        raise Exception( "not all data available" )

    if not miner.save_available:
        miner.copy_data( to_folder )


def rko_to_gsa( folder='gsa_dataset' ):
    ''' find, open, and analyze data in all rko files in folder new_dataset_root.
        curve data and analysis results are saveda json file with extension .gsa (Grain Size Analysis)
    '''
    # list all rko files
    miner = data_mining.data_miner( root=folder )
    miner.target_file_extension( '.rko' )

    mgr = curve_mgr() # checks for duplicate line definitions
    files = []
    for rko in miner.files:
        files.append( rko_file(rko) ) # read file and parse data

        # duplicate check
        for gs in files[-1].gsa_data: # add ref to file object for each curve in file (curves as indexes)
            mgr.add_curve( [files[-1].gsa_data[gs]['x'], files[-1].gsa_data[gs]['y']], files[-1] )


    duplicates = mgr.get_duplicates() # lists file objects containing same curves
    for some_file in duplicates:
        some_file.not_unique() # mark duplicate data from in set

    for file in files:
        file.classify_gsa()
        file.save_as_gsa() # duplicates not saved!

        #plotter = gsa_plotter()
        #plotter.plot_gsa( file.gsa_data )


def prv_to_rfc( folder='prv_dataset' ):
    miner = data_mining.data_miner( root=folder )
    miner.target_file_extension( '.prv' )

    mgr = curve_mgr() # checks for duplicate line definitions
    files = []
    for path_to_prv in miner.files:
        files.append( prv_file(path_to_prv) )

        mgr.add_curve( files[-1].rfc_data(), files[-1] )

    duplicates = mgr.get_duplicates()

    for some_file in duplicates:
        some_file.not_unique() # mark duplicate data from in set

    for file in files:
        file.classify_rfc()
        file.save_as_rfc() # duplicates not saved!


def tidy_up( folder='gsa_dataset', ext='.rko', new_ext='.gsa' ):
    '''delete source files from positions where duplicate control resulted in no new files being generated
    '''
    miner = data_mining.data_miner( root=folder )
    subject_paths = miner.target_file_extension( ext )
    res_paths = miner.target_file_extension( new_ext )
    res_paths_lower = [g.lower() for g in res_paths]
    all_files = miner.list_all_files()

    # construct list of unwanted files
    subject_basename = [r[:-4] for r in subject_paths]
    template_to_delete = [r.lower() for r in subject_basename if (r+new_ext).lower() not in res_paths_lower]
    files_to_delete = [f for f in all_files if f.lower()[:-4] in template_to_delete]

    # remove files with no subject match (SNDs)
    for some_file in files_to_delete:
        os.remove( some_file )

    # remove subject-files
    subject_paths = [r for r in subject_paths if r not in files_to_delete]
    for subject_path in subject_paths:        
        os.remove( subject_path )


def prep_SND_data( folder='gsa_dataset', saves_folder='', ext='' ):    
    save_path = os.path.join( saves_folder, 'tsg_' + ext + '.pkl' )

    tsg = training_set_generator( root=folder, save_file_path=save_path )

    if tsg.has_saved_data(): tsg.data_from_file()
    else: tsg.load_data() # ~45sec

    if True: # relatively quick < 1 min
        start=time.time()
        tsg.parse_snd_files()
        tsg.save_results( multiple_saves=True )
        end = time.time()
        print(round(end-start,2))
    if True: # very slow < 30 min
        start=time.time()
        tsg.add_lowess( [0.20,0.30,0.40] ) # m
        tsg.save_results( multiple_saves=True )
        end = time.time()
        print(round(end-start,2))
    if True: # instant ~1 sec
        start=time.time()
        tsg.add_qn( 0.30 ) # m
        tsg.save_results( multiple_saves=True )
        end = time.time()
        print(round(end-start,2))

    print( tsg.get_counts() )

    if False: tsg.check_coordinates() # duplicate control and coordinate check


def prep_groups( eps=1000, n_pts=5, folder='gsa_dataset', saves_folder='', ext='', rebuild_groups=False, calc_d=False, to_figure=True ):
    save_path = os.path.join( saves_folder, 'tsg_' + ext + '.pkl' )
    tsg = training_set_generator( root=folder, save_file_path=save_path )
    if not tsg.has_saved_data(): exit()
    tsg.data_from_file()
    tsg.prep_groups( eps=eps, n_pts=n_pts, rebuild_groups=rebuild_groups, calc_d=calc_d, to_figure=to_figure )
    tsg.save_results( multiple_saves=True )


def generate_training_data( folder='gsa_dataset', output_folder='', method = 'tot', intervals=0.3, saves_folder='', ext='', data_ext='' ):
    save_path = os.path.join( saves_folder, 'tsg_' + ext + '.pkl' )
    tsg = training_set_generator( root=folder, save_file_path=save_path )
    if not tsg.has_saved_data(): exit()
    tsg.data_from_file()


    if not tsg.fetchers: # data-fetchers
        # read gsa files and populate fetchers
        print('defining data fetchers')
        for i in tqdm(range(len(tsg.files))): # ~1 min
            if tsg.files[i].has_method( method ):
                if ext=='rko' or ext=='prv':
                    tsg.load_label_data( tsg.files[i], method, data_ext )
                else:
                    raise(Exception('need to implement somethong here'))
        #tsg.save_results( multiple_saves=True )
    # 3461 (all gsa) -> 3128 (gsa w.data)


    if isinstance( intervals, float ): intervals=[intervals]

    if output_folder!='' and not os.path.isdir(output_folder): os.mkdir( output_folder )

    for interval in intervals:
        f_name = os.path.join( output_folder, 'd_set_' + ext + '_' + str(interval) + 'm.json')
        tsg.save_to_json( tsg.mine_data( interval ), f_name )
    #print( np.unique( tsg.group_summary, return_counts=True ) )

def check_doubles( folder_a, folder_b ):
    # list all .snd files in both folders
    miner_a = data_mining.data_miner( folder_a )
    miner_b = data_mining.data_miner( folder_b )
    miner_a.target_file_extension('.snd')
    miner_b.target_file_extension('.snd')

    # remove folders a&b from lists
    files_a = [fa.replace(folder_a,'') for fa in miner_a.files]
    files_b = [fb.replace(folder_b,'') for fb in miner_b.files]

    # create list of matches in folder_b
    b_in_a = [ fb for fb in files_b if fb in files_a ]

    # reconstruct full path + path to fallcone file
    to_delete = [ os.path.join( folder_b, fb[1:]) for fb in b_in_a ]
    td_accomp = [ td[:-3] + 'rfc' for td in to_delete ]

    # delete desired files (here 388 files)
    [ os.remove(td) for td in to_delete if os.path.isfile(td) ]
    [ os.remove(tda) for tda in td_accomp if os.path.isfile(tda) ]


if __name__ == '__main__':
    output_folder = 'data_training'
    saves_folder = 'saves'
    root = 'C:\\GuDb_data'
    desired_intervals = [ 0.2, 0.3, 0.4, 0.5, 0.8, 1.0, 1.2, 1.4, 1.8, 2.0 ]
    datasets = {
        '.prv': ('data_sensitive','.rfc') , # fall cone data
        '.rko': ('data_gsa', '.gsa'), # gsa data
    }

    if not os.path.isdir( saves_folder ): os.makedirs( saves_folder )

    #check_doubles( folder_a=datasets['.rko'][0], folder_b=datasets['.prv'][0] ) # removed 388(x2) files from prv dataset

    for ext, (folder, new_ext) in datasets.items():
        link_and_copy_data( from_folder=root, to_folder=folder, ext=ext, saves_folder=saves_folder ) # searches for files and copies to local folder

        #if True: # run first to save time on SND prepping (some get deleted)
        #    if ext.lower()=='.rko': # 74.4MB ( 9.516 files)
        #        rko_to_gsa( folder=folder ) # dataset: 98.6MB ()
        #        tidy_up( folder=folder, ext=ext, new_ext=new_ext ) # dataset: 91.0MB (8.972 files)
        #    elif ext.lower()=='.prv':
        #        prv_to_rfc( folder=folder )
        #        tidy_up( folder=folder, ext=ext, new_ext=new_ext )

        #prep_SND_data( folder=folder, saves_folder=saves_folder, ext=ext[1:] )
        prep_groups( eps=20000, n_pts=1, folder=folder, saves_folder=saves_folder, ext=ext[1:], calc_d=False, rebuild_groups=True, to_figure=True  )
        #generate_training_data( intervals=desired_intervals, output_folder=output_folder, folder=folder, saves_folder=saves_folder, ext=ext[1:], data_ext= new_ext[1:] ) # method='tot'
        a=1