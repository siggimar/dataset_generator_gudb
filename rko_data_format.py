import textwrap
import numpy as np


# class written to extract GSA data from .rko files.
# it extracts GSA curves, but does not attempt classification
#
# for label generation see: class in ngf_grain_size_analysis.py


class rko_data():
    def __init__( self, max_decimals=None ):
        self.max_decimals = max_decimals


    def parse_line( self, some_line ):
        hooks = [
            #'122130166 004003A  12         1.7-3     Sandig siltig leirig matriale 92 T49 26', # depth range >1m should not validate
            #'110604002 001181A  Hull5      5.35      Leire',
            ]
        
        for h in hooks:
            if h in some_line:
                a=1 # used to plce debug breakpoints
                break
        
        self.data = some_line
        self.gsa_definition = {}

        self.calc_name()
        self.calc_depths()
        self.validates = self.validate_input()
        self.calc_gsa_def()
        return self.gsa_definition


    def calc_gsa_def( self ):
        if not self.validates: return

        self.gsa_definition['d'] = self.d
        self.gsa_definition['d_min'] = self.d_min
        self.gsa_definition['d_max'] = self.d_max
        self.gsa_definition['d_range'] = self.d_range
        self.gsa_definition['name'] = self.name


    def calc_depths( self ): # if OK: returns value or center of interval
        d, d_min, d_max, d_range, validates = [ 0, 0, 0, 0, False ]

        d_val = self.data[30:40].strip().lower()
        d_val = d_val.replace( ',', '.' )
        d_val = d_val.replace( 'm.', '' )
        d_val = d_val.replace( 'm', '' )

        if '-' in d_val: # depth defined as range
            depths = d_val.split( '-' )
            depths[0] = depths[0].strip()
            depths[1] = depths[1].strip()
            depths[0] = depths[0].split( ' ' )[0]
            depths[1] = depths[1].split( ' ' )[0]

            if depths[0].replace('.', '').isnumeric() and depths[1].replace('.', '').isnumeric():
                d_min = float( depths[0] )
                d_max = float( depths[1] )
                d = (d_min+d_max) / 2
                d_range = abs( d_max-d_min )
                validates = True
        else: # value
            if ( d_val.replace('.', '').isnumeric() ) and ( len(d_val)-len(d_val.replace('.','')) < 2 ):
                d = float( d_val )
                d_min, d_max = d, d
                validates = True
        self.d, self.d_min, self.d_max, self.d_range, self.d_validates = d, d_min, d_max, d_range, validates


    def calc_name( self ):
        if len(self.data) < 319: # 318
            self.name = self.data[17:24].strip()
        else: # 319 & 320
            self.name = self.data[19:24].strip()


    def calc_XY( self ): # extract grain size curve
        scale = np.log10(63000)*25/11 #values stored in plot_scale in RKO
        numeric_data = self.data[79:287].strip()
        xplt_y = textwrap.wrap(numeric_data, 4)
        xplt = [ float(x) for x in xplt_y[0::2] ] # plot coordinates
        y = [ float(y) for y in xplt_y[1::2] ] # % passed
        x = [ 10**( x*scale/25 ) / 1000 for x in xplt ] # grain size in mm

        zipped_xy = zip( x, y ) # sort XY pairs by fractions (smallest to largest)
        sorted_pairs = sorted( zipped_xy )

        tuples = zip( *sorted_pairs )
        x, y = [ list(some_tuple) for some_tuple in  tuples ]
        if self.max_decimals is not None:
            x = [ round(some_x,self.max_decimals) for some_x in x ]
        return x, y


    def validate_input( self ):
        # drop tests with logged errors
        if 'error' in self.data.lower(): return False

        # only allow precise lengths
        if len(self.data) < 318 or len(self.data) > 320: return False

        # data-shift anomaly fix for 320 data (see ... '1101606007 001017A', ...)
        if len(self.data) == 320:
            if (self.data[30] == ' ' and self.data[31] != ' ' ): # depth shifed by 1 char
                if (self.data[40] == ' ' and self.data[41] != ' ' ): # class shifted by 1 char
                    self.raw_data = self.data[0:18] + ' ' + self.data[20:]

        # only numeric curve definitions
        if not self.data[79:].strip().replace( '.','' ).replace( ' ', '' ).isnumeric(): return False

        # require at least 2 points on curve

        if len(self.data[79:]) - len(self.data[79:].replace('.','')) < 4: return False

        # require named positions
        if self.name == '' or self.name.lower() == 'error': return False

        # require depth definition
        if not self.d_validates: return False

        if self.d_range > 1: return False

        # check if x & y are strictly increasing
        x, y = self.calc_XY()
        x_increasing = all(i <= j for i, j in zip(x, x[1:]))
        y_increasing = all(i <= j for i, j in zip(y, y[1:]))
        if (not x_increasing) or (not y_increasing): return False # require strictly increasing

        self.gsa_definition['x'], self.gsa_definition['y'] = x, y

        return True # validates (passed short circuits)