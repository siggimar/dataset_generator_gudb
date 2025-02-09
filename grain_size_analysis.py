import numpy as np
from gsa_extrapolator import extrapolate_xy, y_of_x_by_points, x_of_y_by_points

# class to assign soil name based on the Norwegian NGF method.
# For details, see NGF bulletin #2: https://ngf.no/publikasjoner/melding-nr-2-veiledning-for-symboler-og-definisjoner-i-geoteknikk-1982/


class ngf_grain_size_analysis():
    '''
        grain size analysis according to the Norwegian Geotechnical Society (NGF) bulletin nr. 2 from 2011
    '''


    def __init__( self, add_details=True, max_decimals=2 ):
        self.soil_names = [ 'Leire', 'Silt', 'Sand', 'Grus', 'Stein', 'Materiale' ] # fraction name + general soil name
        self.soil_adjectives = [ 'Leirig ', 'Siltig ', 'Sandig ', 'Grusig ', 'Steinig ' ]

        # definitions for classification
        self.classification_diameters = [ 0.002, 0.063, 2, 63 ] # material fraction size boundaies
        self.scaling_diameters = [20, 63 ] # for scaling during classification (see NGF bulletin #2)

        # definitions for determining frost heave class
        self.frost_heave_classification_diameters = [ 0.002, 0.02, 0.2 ]
        self.frost_heave_scaling_diameters = [ 20 ]

        # definitions for coefficient of uniformity & curvature
        self.cu_fractions = [ 60, 10, 75, 25 ]
        self.cc_fractions = [ 30, 10, 60 ]


        self.add_details = add_details
        self.max_decimals = max_decimals


    def classify_gsa( self, gsa_data, ):
        '''adds classification to definition of each gsa curve in gsa_data dict'''
        if not gsa_data: return
        for gs in gsa_data:
            gsa_data[gs]['classification'] = self.classify( gsa_data[gs]['x'], gsa_data[gs]['y'] )


    def classify( self, x, y ):
            x_ext, y_ext = extrapolate_xy( x, y ) # ( if needed expand curve: extrapolate to 0% and 100% )

            # calculate material name
            classification = self.calculate_name( x_ext, y_ext )

            # frost heave
            classification['frost heave class'] = self.calculate_frost_heave_class( x_ext, y_ext )

            # Coefficient of uniformity
            classification['coefficient of uniformity'] = self.calculate_coeff_uniformity( x_ext, y_ext )

            # coefficient_of_curvature
            classification['coefficient of curvature'] = self.calculate_coeff_curvature( x_ext, y_ext )

            return classification


    def calculate_name( self, x, y ):
        fractions = self.calc_fractions( self.classification_diameters, x, y ) # curve y-values at material boundaries
        scaling_fractions = self.calc_fractions( self.scaling_diameters, x, y ) # see NGF bulletin #2

        relative_fractions, \
        corrected_relative_fractions, \
        used_fraction_range \
            = self.calc_derived_fractions( fractions, scaling_fractions )
        details_u_f_s = used_fraction_range.copy()

        adjectives = ''
        first_adjective = ''

        if corrected_relative_fractions[0] >= 30: # short out if clay
            noun = self.soil_names[0]
        else: # name can come from multiple fractions
            i = next( (idx for idx, f_r in enumerate(used_fraction_range) if f_r >= 100), len(used_fraction_range) )
            #for f_r in used_fraction_range: # exchange with 1-liner?
            #    if f_r > 100:
            #        break
            #    i += 1
            noun = self.soil_names[i]
            if i<5:used_fraction_range[i] = -1 # remove noun from adjectives

            sorted_f_ranges, sorted_adjectives \
                = zip(*sorted(zip(used_fraction_range, self.soil_adjectives), reverse=True))
            for f_r, adj in zip(sorted_f_ranges, sorted_adjectives):
                if f_r<0: break
                adjectives += adj
                if first_adjective=='': first_adjective=adj

        max_2_class = first_adjective + noun
        res = { 'main_class': noun, 'max_2_class':  max_2_class, 'full result': adjectives + noun }

        if self.add_details: 
            res['details'] = self.add_fractions( relative_fractions, corrected_relative_fractions, details_u_f_s )

        return res


    def add_fractions( self, rel_fractions, corr_rel_fractions, used_fraction_range ):   # store for detailed analysis
            details = {}
            for rf, crf, ufr, sn in zip( rel_fractions, corr_rel_fractions, used_fraction_range, self.soil_names ):
                details[sn] = { 
                    'w%': round( rf, self.max_decimals ),
                    'corr. w%': round( crf, self.max_decimals ),
                    '%range': round( ufr, self.max_decimals )
                    }

            return details


    def calculate_frost_heave_class( self, x, y ):
        fh_fractions = self.calc_fractions( self.frost_heave_classification_diameters, x, y )
        fh_scaling_fractions = self.calc_fractions( self.frost_heave_scaling_diameters, x, y )

        if fh_scaling_fractions[0] == 0: fh_scaling_fractions[0] = 100

        for i in range( len(fh_fractions) ):
            fh_fractions[i] = fh_fractions[i] / fh_scaling_fractions[0] * 100 # % of material <20mm

        # calculate frost-heave class
        frost_heave_class = '*' # should never be end result

        if fh_fractions[1] < 3:
            frost_heave_class = 'T1'
        elif fh_fractions[1] <= 12:
            frost_heave_class = 'T2'
        else: 
            if fh_fractions[2]>50 and fh_fractions[0]<40:
                frost_heave_class = 'T4'
            else: # T3
                frost_heave_class = 'T3'

        if frost_heave_class == '*':
            a=1

        return frost_heave_class 


    def calculate_coeff_uniformity( self, x, y ):
        diameters = self.calc_diameters( self.cu_fractions, x, y )

        if diameters[1]!=0: # [ d_60, d_10, d_75, d_25 ]
            return round(diameters[0] / diameters[1], self.max_decimals )
        elif diameters[3]!=0:
            return round(diameters[2] / diameters[3], self.max_decimals )
        return -1 # error


    def calculate_coeff_curvature( self, x, y ):
        diameters = self.calc_diameters( self.cc_fractions, x, y )

        if diameters[1] * diameters[2] != 0: # [ d_30, d_10, d_60 ]
            return  round( (diameters[0])**2 / (diameters[1]*diameters[2]), self.max_decimals )
        return -1 # error


    def calc_fractions( self, classification_diameters, x, y ):
        '''calculates w% with diameters less than (y values) given diameter (x-values)'''
        fractions  = [] # curve values at material boundaries
        for c_d in classification_diameters:
            x1, y1, x2, y2 = self.get_x1_to_y2_from_x( c_d, x, y ) # gets curve points
            fractions.append( y_of_x_by_points( c_d, x1, y1, x2, y2, type_x='log', type_y='lin') )
        return fractions


    def calc_diameters( self, fractions, x, y ):
        '''calculates diameters (x-values) given w% with diameter less than (y-values)'''
        diameters = []
        for fr in fractions:
            x1, y1, x2, y2 = self.get_x1_to_y2_from_y( fr, x, y ) # gets curve points            
            diameters.append ( x_of_y_by_points( fr, x1, y1, x2, y2, type_x='log', type_y='lin') )
        return diameters


    def calc_derived_fractions( self, fractions, scaling_fractions ):
        # in case of 0, the dividend will also be 0 -> change to 0/100
        if scaling_fractions[0] == 0: scaling_fractions[0] = 100
        if scaling_fractions[1] == 0: scaling_fractions[1] = 100

        # fraction of curve representing each material
        relative_fractions = [ #fractions at [ w%<0.002, w%<0.063, w%<2, w%<63 ] mm
            fractions[0],                # %w for d<0.002 mm             : clays
            fractions[1] - fractions[0], # %w for d ∈ [0.002mm, 0.063mm] : silts
            fractions[2] - fractions[1], # %w for d ∈ [0.063mm, 2mm]     : sands
            fractions[3] - fractions[2], # %w for d ∈ [2mm, 63mm]        : gravels
            100 - fractions[3]           # %w for d>63mm                 : stones
            ]

        corrected_rel_fractions = [ # often same as fractions!
            relative_fractions[0] / scaling_fractions[0] * 100, # of % of material < 20mm
            relative_fractions[1] / scaling_fractions[0] * 100,
            relative_fractions[2] / scaling_fractions[1] * 100, # of % of material < 63mm
            relative_fractions[3] / scaling_fractions[1] * 100,
            relative_fractions[4]
        ]

        used_fraction_range = [ # first u_f_r>1: main class!,  0-1: adjectives, <0: not listed
            (corrected_rel_fractions[0] - 5) / 10 * 100,  # clay
            (corrected_rel_fractions[1] - 15) / 30 * 100, # silt
            (corrected_rel_fractions[2] - 20) / 40 * 100, # sand
            (corrected_rel_fractions[3] - 20) / 40 * 100, # gravel
            (corrected_rel_fractions[4] - 20) / 40 * 100 # stone
        ]
        return relative_fractions, corrected_rel_fractions, used_fraction_range


    def get_x1_to_y2_from_x( self, some_x, x, y ):
        # returns points on either side of the given value (or 2 closest points)
        for i in range(len(x) - 1):
            x1 = x[i]
            x2 = x[i+1]
            y1 = y[i]
            y2 = y[i+1]
            if x2 > some_x: break
        return x1, y1, x2, y2


    def get_x1_to_y2_from_y( self, some_y, x, y ):
# returns points on either side of the given value (or 2 closest points)
        for i in range(len(y) - 1):
            x1 = x[i]
            x2 = x[i+1]
            y1 = y[i]
            y2 = y[i+1]
            if y2 > some_y: break
        return x1, y1, x2, y2


if __name__=='__main__':
    # example curve missing parts at both ends
    x = [0.0018, 0.0029, 0.0057, 0.0079, 0.011, 0.020, 0.030, 0.040, 0.063, 0.13, 0.25, 0.30]
    y = [33, 41, 56, 64, 72, 81, 83, 87, 92, 94, 95, 97]

    if False: # Leire (T4)
        x=x
        y=y
    elif True: # Leire (T3)
        x=x
        y = [yi*0.6+20 for yi in y]
    elif False: # Siltig Sandig Grusig Materiale (T4)
        x = [xi*10 for xi in x]
        y = [yi-16 for yi in y]
    elif False: # Leirig Sandig Silt (T4)
        y = [yi-16 for yi in y]
        y[0] = 5
    elif False: # Sandig Siltig Grusig Materiale (T2)
        x = [xi*15.5 for xi in x]
        y = [yi-16 for yi in y]
    elif False: # Siltig Sand (T1)
        x = [xi*35 for xi in x]
        y = [yi*1.18-16 for yi in y]

    x_extr, y_extr = extrapolate_xy( x, y )
    classifier = ngf_grain_size_analysis()
    res = classifier.classify( x, y )

    import gsa_plotter
    plotter = gsa_plotter.gsa_plotter()
    fig, ax, ax2 = plotter.get_grain_size_fig()
    ax.plot(x_extr, y_extr, c='r', lw=2, ls='--')
    ax.plot(x, y, c='b', lw=2, ls='-', label=res['full result'] + ' (' + res['frost heave class'] + ')')
    ax.legend()

    plotter.show()