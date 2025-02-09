import os
import json
from rko_data_format import rko_data
from grain_size_analysis import ngf_grain_size_analysis


# class that reads prv files, parses them using the 'rko_data' class.
# classification based on ngf procedures.
# saves results as .gsa files (a json format)


class rko_file():
    def __init__( self, file_path, save_readable_gsa=True ):
        self.rko_path = file_path
        self.save_readable = save_readable_gsa # costs discspace
        self.is_unique = True

        self.raw_rko_file = self.read_file()
        self.gsa_data = self.parse_file()


    def read_file( self ):
        with open( self.rko_path, 'r' ) as f:
            contents = f.read()
        return contents


    def parse_file( self ):
        data = {}
        while True: # remove double line breaks
            n = len( self.raw_rko_file )
            self.raw_rko_file = self.raw_rko_file.replace( '\n\n', '\n' )
            if len( self.raw_rko_file )<n: continue
            break
        rko_lines = self.raw_rko_file.split( '\n' )


        for some_line in rko_lines:
            if len(some_line.strip())==0: continue # skip empty line
            rko_parser = rko_data(max_decimals=6) # reset
            gs_data = rko_parser.parse_line( some_line )
            if gs_data: data[ gs_data['d'] ] = gs_data # no empty definitions
        return data


    def not_unique( self ): # marked as duplicate by curve manager
        self.is_unique = False


    def path_components( self, full_path ):
        folder, filename = os.path.split( full_path )
        base_name, extension = os.path.splitext( filename )

        return folder, filename, base_name, extension


    def classify_gsa( self ):
        classifier = ngf_grain_size_analysis()
        if self.gsa_data: classifier.classify_gsa( self.gsa_data )


    def save_as_gsa( self ):
        if self.is_unique:
            folder, _, base_name, _ = self.path_components( self.rko_path )
            gsa_file_path = os.path.join( folder, base_name + '.gsa' )
            with open( gsa_file_path, 'w' ) as f:
                if self.save_readable:
                    f.write( json.dumps(self.gsa_data, indent=4) )
                else:
                    json.dump( self.gsa_data, f )

        else:
            print('I\'m not unique: ' + self.rko_path + '                                  ', end='\r' )