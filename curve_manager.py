# compiles a dict of curve hashes as the data-mining progresses
#, checking if curves have been encountered before.
#
# class inspired by state-managers from NTNU course IT3105
# worked perfectly to eliminate copies of data from the resulting sets.

class curve_mgr(): # duplicate check
    def __init__( self ):
        self.curves = {}


    def add_curve( self, curve, file_object ):
        xy = tuple(curve[0]+curve[1])
        h = hash( xy ) # add (join), ->(immutable)<-, hash

        if h in self.curves: # duplicates get multiple elements
            self.curves[h].append( file_object )
        else:
            self.curves[h] = [ file_object ]


    def get_duplicates( self ):
        duplicates = []
        for k, v in self.curves.items():
            if len(v)>1: # check for multiple elements
                self.add_duplicates( v, duplicates )
        return duplicates


    def add_duplicates( self, duplicates, d_array ):
        for d in duplicates:
            if d not in d_array:
                d_array.append(d)