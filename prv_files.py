import os
import json
from prv_data_format import prv # general class definition for parsing prv file data


# class that reads prv files, parses them using the 'prv' class.
# classification uses curfc based on NVE guidelines (quick<=0.5kPa, Brittle<=2kPa otherwise not sensitive)
# saves results as .rfc files (a json format)


class prv_file():
    '''prv file class for the specialized purpose of classifying and organizing remolded fall cone data'''
    def __init__( self, file_path, save_readable_gsa=True ):
        self.file_path = file_path
        self.save_readable = save_readable_gsa # costs discspace
        self.is_unique = True

        self.raw_prv_file = self.read_file()
        self.prv_data = prv( self.raw_prv_file, self.file_path )

        self.rfc_data_dict = self.parse()


    def read_file( self ):
        with open( self.file_path, 'rb' ) as file:
            contents = file.read()
        return contents


    def not_unique( self ): # marked as duplicate by curve manager
        self.is_unique = False


    def path_components( self, full_path ):
        folder, filename = os.path.split( full_path )
        base_name, extension = os.path.splitext( filename )

        return folder, filename, base_name, extension

    
    def parse( self ):
        res = {}

        for some_id in self.prv_data.fcr:
            res[some_id] = {
                'd': some_id,
                'rfc': self.prv_data.fcr[some_id],
                'name': os.path.splitext(
                            os.path.split( os.path.normpath( self.file_path ) )[1] 
                        )[0]
                }

        if not res: self.not_unique() # empty

        return res


    def rfc_data( self ): # returns [ [D], [rfc] ]
        ds, rfcs = [], []
        for k, v in self.rfc_data_dict.items():
            ds.append( k )
            rfcs.append( v['rfc'] )
        return [ ds, rfcs ]


    def classify_rfc( self ):
        if self.is_unique:
            for d in self.rfc_data_dict:
                clf ={}                
                clf['full result'] = 'Not sensitive'
                if self.rfc_data_dict[d]['rfc'] <= 2: # NS8015.  data copied before ISO17892-6-2017 implementation
                    clf['full result'] = 'Brittle'
                if self.rfc_data_dict[d]['rfc'] <= 0.5:
                    clf['full result'] = 'Quick clay'
                
                self.rfc_data_dict[d]['classification'] = clf



    def save_as_rfc( self ):
        if self.is_unique:
            folder, _, base_name, _ = self.path_components( self.file_path )
            rfc_file_path = os.path.join( folder, base_name + '.rfc' )
            with open( rfc_file_path, 'w' ) as f:
                if self.save_readable:
                    f.write( json.dumps(self.rfc_data_dict, indent=4) )
                else:
                    json.dump( self.rfc_data_dict, f )

        else:
            print('I\'m not unique: ' + self.file_path + '                                  ', end='\r' )