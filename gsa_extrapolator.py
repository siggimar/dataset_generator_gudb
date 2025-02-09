import numpy as np


def extrapolate_xy( x, y ):
    '''
        Function used to extrapolate grain size analysis (gsa) curves so that they reach 
        well beyond the definition area of x ∈ [0.001, 100] (mm) and y ∈ [0, 100] (%).

        Curves are extrapolated based on the first two and last two values if needed.
        
        If the first/last two y-values are the same the curve gets assigned an x as the
        first value of the next order of magnitude while the y is set to 0 or 100.
            start:  (x0,y0)=(0.1,10),... -> (x0,y0)=(0.01,0), (x1,y1)=(0.1,10)
            end:  (x10,y10)=(55,80).  -> (x10,y10)=(55,80), (x11,y11)=(100,100)

        Done to secure a full definition of the gsa curve for soil classification.

        Put in separate file to ease verification
    '''

    y = [max(min(some_y, 100), 0) for some_y in y] # first apply Y bounds

    if y[-1] < 100: # calculate up to 100
        if y[-2] != y[-1]: # linear interpolation
            x = x + [ x_of_y_by_points( 100, x[-2], y[-2], x[-1], y[-1], type_x='log', type_y='lin') ]
        else: # flat end, X at next order of magnitude, Y at 100
            x = x + [ 10**(np.floor(np.log10(x[-1]))+1) ]
        y.append( 100 )

    if y[0] > 0: # calculate down to 0
        if y[1] != y[0]: # same as above
            x_start = [ x_of_y_by_points( 0, x[0], y[0], x[1], y[1], type_x='log', type_y='lin') ]
            x = x_start + x
        else:
            x_start = [ 10**(np.floor(np.log10(x[0]))) ]
            x = x_start + x
        y = [ 0 ] + y

    # expand definition beyond gsa figure range
    x = [ 0.0001 ] + x + [ 1000 ]
    y = [ y[0] ] + y + [ y[-1] ]
    return x, y


def x_of_y_by_points( y, x1, y1, x2, y2, type_x='lin', type_y='lin'):
    '''
        x_of_y_by_points (and y_of_x_by_points) calculate x and y values based 
        on coordinates, in any combination of linear/logarithmic scales in 2D.
        Axis set to log having any value <= 0 defaults to linear axis
    '''
    log_x = is_log( type_x )
    log_y = is_log( type_y )

    # short circuit for constant y
    if y1==y2:
        if y1>50:
            return x1
        else:
            return x2

    if (log_y and y>0 and y1>0 and y2>0):
        if (log_x and x1>0 and x2>0): # log-log
            x = 10**( np.log10( y/y1 ) * np.log10( x1/x2 ) / np.log10( y1/y2 ) + np.log10( x1 ) )
        else: # lin-log
            x = np.log10( y/y1 ) * (x1 - x2) / np.log10( y1/y2 ) + x1
    else:
        if (log_x and x1>0 and x2>0): # log-lin
            x = 10**( (y - y1) * np.log10( x1/x2 ) / (y1 - y2) + np.log10( x1 ) )
        else: # lin-lin
            x = (y - y1) * (x1 - x2) / (y1 - y2) + x1
    return x


def y_of_x_by_points( x, x1, y1, x2, y2, type_x='lin', type_y='lin'):
    log_x = is_log( type_x )
    log_y = is_log( type_y )

    if (log_y and y1>0 and y2>0):
        if (log_x and x>0 and x1>0 and x2>0): # log-log
            y = 10**( np.log10( x/x1 ) * np.log10( y1/y2 ) / np.log10( x1/x2 ) + np.log10( y1 ) )
        else: # lin-log
            y = 10**( (x - x1) * np.log10(y1/y2) / (x1-x2) + np.log10( y1 ) )
    else:
        if (log_x and x>0 and x1>0 and x2>0): # log-lin
            y = np.log10( x/x1 ) * ( y1-y2 ) / np.log10( x1/x2 ) + y1
        else: # lin-lin
            y = (x - x1) * (y1 - y2) / (x1 - x2) + y1
    return y


def is_log( some_type ):
    some_type = some_type.lower() if ( some_type.lower().strip() in ['lin', 'log'] ) else 'lin'
    return ( some_type=='log' )


if __name__=='__main__': # visualize frunction 
    show_extended = False

    # example curve missing parts at both ends
    x = [0.0018, 0.0029, 0.0057, 0.0079, 0.011, 0.020, 0.030, 0.040, 0.063, 0.13, 0.25, 0.5]
    y = [33, 41, 56, 64, 72, 81, 83, 87, 92, 94, 95, 97]
    x_extr, y_extr = extrapolate_xy( x, y )

    import gsa_plotter
    plotter = gsa_plotter.gsa_plotter()
    fig, ax, ax2 = plotter.get_grain_size_fig()
    ax.plot(x_extr, y_extr, c='r', lw=2, ls='--')
    ax.plot(x, y, c='b', lw=2, ls='-')

    if show_extended:
        ax.set_ylim( -10, 110 )
        ax.set_xlim (0.0001, 200 )
        ax2.set_ylim( -10, 110 )
        ax2.set_xlim (0.0001, 200 )

    plotter.show()