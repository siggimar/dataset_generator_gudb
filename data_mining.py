import pickle
import matcher
import os
import shutil
import snd_files
import rapidfuzz

# class written to help track down total soundings and RKO results

class data_miner():
    def __init__( self, root, file_type='.rko', saves_folder='' ):
        self.files = []
        self.root = os.path.normpath( root )
        self.matcher = matcher.matcher( root ) # this introduces 'ad-hoc' matching procedures

        self.save_path = os.path.join( saves_folder, 'matches_' + file_type.lower().replace('.', '') + '.pkl' )
        self.save_available = os.path.isfile( self.save_path )


    def target_file_extension( self, some_extension ):
        ext = some_extension.lower()
        self.files = [] # reset

        # r=root, d=directories, f = files
        for r, _, f in os.walk( self.root ):
            for file in f:
                _, file_extension = os.path.splitext( file )
                if ext in file_extension.lower():
                    self.files.append( os.path.join( r, file ) )
        return self.files


    def list_all_files( self ):
        files = []
        for r, _, f in os.walk( self.root ):
            for file in f:
                files.append( os.path.join( r, file ) )
        return files


    def look_for_soundings( self ):
        self.matcher.group_match_summarize( self.files )
        self.matches = self.matcher.summary


    def save_results( self, saves_folder='' ):
        with open( self.save_path, 'wb' ) as f:
            pickle.dump( self.matches, f )


    def load_saved_result( self ):
        with open( self.save_path , 'rb' ) as f:
            self.matches = pickle.load( f )


    def matching_files_exist( self ):
        found_rko = 0
        found_match = 0

        for f, m in self.matches: # ok to unpack?
            if os.path.isfile( f ): found_rko += 1
            if os.path.isfile( m ): found_match += 1

        return found_rko==len(self.matches) and found_match==len(self.matches)


    def copy_data( self, new_root ):
        # prep root to_folder (eg 'gsa_dataset\\')
        if os.path.isdir( new_root ): shutil.rmtree( new_root ) # delete new_root if exists
        if not os.path.isdir( new_root ): os.makedirs( new_root ) # always because ↑

        for f, m in self.matches:
            # prep regional folder <root to_folder> \\ <regional folder> \\
            region_id = os.path.normpath( m ).split(os.sep)[2] #  ex:'01 Aust-Agder'
            to_folder = os.path.join( new_root, region_id )
            if not os.path.isdir( to_folder ): os.makedirs( to_folder ) # ex:'<new_root>/01 Aust-Agder'

            # construct target filename 
            path, filename = os.path.split( os.path.normpath( m ) )
            base_name, extension = os.path.splitext( filename )
            f_path, f_filename = os.path.split( os.path.normpath( f ) )
            f_base_name, f_extension = os.path.splitext( f_filename )
            to_m = os.path.join( to_folder, filename )

            # copy SND file to new folder
            m = self.check_for_better_m( m ) # essential for RFC study -> 90% of collected data
            if not os.path.isfile( to_folder ): shutil.copy2( m, to_m)

            new_subject_path = os.path.join( to_folder, base_name + f_extension.lower() ) # target filename

            if os.path.isfile( new_subject_path ): # append to existing file (for rko)
                new_f_cont = self.read_file_contents( new_subject_path )
                from_f_cont = self.read_file_contents( f )

                if from_f_cont in new_f_cont: continue # file already a part of new rko file

                from_f_cont = '\n' + self.decode_and_sanitize( from_f_cont )

                with open( new_subject_path, 'a' ) as df:
                    df.write(from_f_cont)
            else:
                shutil.copy2( f, new_subject_path ) # copy rko file

    def check_for_better_m( self, m ):
        '''
        some have practiced adding new positions for every method (TOT CPT PRV DRT,..)
        for these cases this module tries to find the file positions
        '''
        if not hasattr(self, 'coord_SND'): self.coord_SND = {}
        
        rem=2

        file_size = os.path.getsize( m )

        if file_size<400: #
             
            print('looking at file: ' + m + ' (' + str(file_size) + ')' )
            folder, filename, base_name, extension = self.path_components( m )
            neighbors = os.listdir( folder )

            trim_len = -1 * min( len(base_name),rem )
            f_name_template = base_name[:trim_len]

            neighbors = [ os.path.join(folder, f) for f in neighbors if f_name_template in f and f!=filename and extension in f ]
            d_neigbors = [ rapidfuzz.distance.Levenshtein.distance(f, m) for f in neighbors ]
            if d_neigbors: d_neigbors, neighbors= zip(*sorted(zip(d_neigbors, neighbors), key=lambda x: x[0])) # sort ascending dist
            
            m_snd = snd_files.snd_file( m )
            m_snd.parse_raw_data()
            mx, my = m_snd.utm_coords['x'], m_snd.utm_coords['y']

            for n in neighbors:
                n_filesize = os.path.getsize( n )
                if n_filesize<400:continue # skip small files
                
                if n in self.coord_SND: # 1000x faster by storing files in memory
                    n_snd = self.coord_SND[n]
                else:
                    n_snd = snd_files.snd_file( n )
                    n_snd.parse_raw_data()
                    self.coord_SND[n] = n_snd

                nx, ny = n_snd.utm_coords['x'], n_snd.utm_coords['y']

                if ( (mx-nx)**2 + (my-ny)**2 )**0.5 < 2: # position close by (r<2m used as definition of same position)
                    if n_snd.has_method( 'tot' ): # total sounding
                        print( ' - found a better candidate: ' + n + ' (' + str(n_filesize) + ')')
                        m=n
                        
                        break
            # get coords
            # for neighbor in neighbors get n_coords
            # if dist( coords, n_coords )<1 and method tot set m as neighbor
            a=1

        return m


    def read_file_contents( self, file_path ):
        with open( file_path, 'rb' ) as file:
            file_contents = file.read()
        return file_contents


    def decode_and_sanitize( self, byte_string ):
        replacements = [ # special characters found to cause problems
            ( b'\xf8', 'ø' ),
            ( b'\xd8', 'Ø' ),
            ( b'\xc5', 'Å' ),
            ( b'\xe5', 'å' ),
            ( b'\x86', 'å' ), # fits data (wrong definition)
            ( b'\x96', '-' )
            ]

        for r in replacements:
            byte_string = byte_string.replace( r[0], chr(ord(r[1])).encode(encoding="utf-8") )
        try:
            utf_string = byte_string.decode( 'utf-8' )
        except UnicodeDecodeError as e:
            print('problem with: ' + str(self.f_name) + f'\nwarning: {e} - ## ignored ##')
            utf_string = byte_string.decode('utf-8', errors='ignore')

        utf_string = utf_string.replace( '\r\n', '\n' )

        return utf_string


    def path_components( self, full_path ):
        folder, filename = os.path.split( full_path )
        base_name, extension = os.path.splitext( filename )

        return folder, filename, base_name, extension