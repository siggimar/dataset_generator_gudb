import matplotlib.pyplot as plt
import numpy as np


# script defines a GSA figure, with fractions used in Norway.

class gsa_plotter():
    def get_grain_size_fig( self ):
        fig_width = 16
        fig_height = 10

        matr_regions = {
            '1': {
                'name': 'Clay',
                'x': [0.001, 0.002, 0.002, 0.001, 0.001],
                'y': [2,2,0,0,2],
                'size' : 14,
                'color' : (255/255, 255/255, 0/255, 0.2)
            }, '2': {
                'name': 'Silt',
                'x': [0.002, 0.063, 0.063, 0.002, 0.002],
                'y': [2,2,1,1,2],
                'size' : 14,
                'color' : (255/255, 127/255, 0/255, 0.2)
            }, '3': {
                'name': 'fine',
                'x': [0.002, 0.0063, 0.0063, 0.002, 0.002],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '4': {
                'name': 'medium',
                'x': [0.006, 0.02, 0.02, 0.0063, 0.0063],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '5': {
                'name': 'coarse',
                'x': [0.02, 0.063, 0.063, 0.02, 0.02],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '6': {
                'name': 'Sand',
                'x': [0.063, 2, 2, 0.063, 0.063],
                'y': [2,2,1,1,2],
                'size' : 14,
                'color' : (0/255, 255/255, 0/255, 0.2)
            }, '7': {
                'name': 'fine',
                'x': [0.063, 0.2, 0.2, 0.063, 0.063],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '8': {
                'name': 'medium',
                'x': [0.2, 0.63, 0.63, 0.2, 0.2],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '9': {
                'name': 'coarse',
                'x': [0.63, 2, 2, 0.63, 0.63],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '10': {
                'name': 'Gravel',
                'x': [2, 63, 63, 2, 2],
                'y': [2,2,1,1,2],
                'size' : 14,
                'color' : (119/255, 119/255, 119/255, 0.2)
            }, '11': {
                'name': 'fine',
                'x': [2, 6.3, 6.3, 2, 2],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '12': {
                'name': 'medium',
                'x': [6.3, 20, 20, 6.3, 6.3],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '13': {
                'name': 'coarse',
                'x': [20, 63, 63, 20, 20],
                'y': [0,0,1,1,0],
                'size' : 10,
                'color' : None
            }, '14': {
                'name': 'Stone',
                'x': [63, 100, 100, 63, 63],
                'y': [0,0,2,2,0],
                'size' : 14,
                'color' : (50/255, 50/255, 50/255, 0.2)
            }
        }

        frost_heave_dots = {
            'x': [ 0.002, 0.02, 0.02, 0.2 ],
            'y': [ 40, 3, 12, 50 ]
        }

        fig = plt.figure(figsize=(fig_width, fig_height))
        ax_2 = fig.add_axes([0.05,0.9,0.9,0.1])
        ax_1 = fig.add_axes([0.05,0.1,0.9,0.8])

    # material size groups
        for m in matr_regions:
            x_m = matr_regions[m]['x']
            y_m = matr_regions[m]['y']
            f_size=matr_regions[m]['size']
            color = matr_regions[m]['color']
            name = matr_regions[m]['name']

            ax_2.plot( x_m, y_m, color='black', linestyle='solid', linewidth=.5)

            x_cen = 10**( (np.log10( x_m[0] ) + np.log10( x_m[1]) )/2 )

            y_cen = ( y_m[1] + y_m[2] )/2
            text = ax_2.text(x_cen, y_cen, name, horizontalalignment='center', \
                verticalalignment='center', color='black', fontsize=f_size)

            if color is not None:
                ax_1.fill_between(x_m[0:2], 100, 0, facecolor=color, interpolate=True)


            {
            'name': 'clay',
            'x': [0.001, 0.002, 0.002, 0.001, 0.001],
            'y': [2,2,0,0,2],
            'size' : 14,
            'color' : (0/255, 142/255, 194/255, 0.5)
            },

        ax_1.scatter( frost_heave_dots['x'], frost_heave_dots['y'], c=(0,0,0) )

        ax_1.set_ylim( 0, 100 )
        ax_1.set_xlim (0.001, 100 )
        ax_2.set_ylim( 0, 2 )
        ax_2.set_xlim (0.001, 100 )
        
        ax_1.set_xscale('log')
        ax_2.set_xscale('log')

        ticks_x_pos = [ 0.002, 0.0063, 0.02, 0.063, 0.2, 0.63, 2, 6.3, 20, 63]
        ticks_x_values = [ '0.002mm', 0.0063, 0.02, '0.063mm', 0.2, 0.63, '2mm', 6.3, 20, '63mm']

        plt.grid(True)
        plt.xticks(ticks_x_pos, ticks_x_values)

        ax_2.axes.xaxis.set_ticks( [] )
        ax_2.axes.yaxis.set_ticks( [] )

        plt.ylabel('% finer', fontsize=14)

        return fig, ax_1, ax_2


    def plot_gsa( self, gsa_data ):
        fig, ax_1, ax_2 = self.get_grain_size_fig()
        for gsa in gsa_data:
            x, y = gsa_data[gsa]['x'],gsa_data[gsa]['y']
            if 'classification' in gsa_data[gsa]: 
                label = gsa_data[gsa]['classification']['full result']
                label += ' (' + gsa_data[gsa]['classification']['frost heave class'] + ')'
            else: label=''

            ax_1.plot(x,y, label=label)

        if label!='': ax_1.legend()
        self.show()

    def show( self ):
        plt.show()