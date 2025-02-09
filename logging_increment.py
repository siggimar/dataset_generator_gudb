from training_set_generator import training_set_generator
import snd_method_checker as m_checker
import matplotlib.pyplot as plt
from map_norway import map_norway


# script runs through all total soundings in given dataset,  and
#   * plots location of points
#   * prints number of soundings having a given logging increment
#   * plots a bar graph showing different increments.
#
# most common:  2.5cm (~65%), 4cm (~24%), 1cm(~8%)
# not specified in standard! - see: https://ngf.no/publikasjoner/melding-nr-9-veiledning-for-utforelse-av-totalsondering-1994/


def plot_increment_counts( increments, counts ):
    fig, ax = plt.subplots()
    
    # creating the bar plot
    increments = [str(i) for i in increments]
    rects = ax.bar( increments, counts, width=0.7 ) # color='maroon'    
    ax.bar_label( rects, padding=3 )

    ax.set_xlabel("Logging increment (m)")
    ax.set_ylabel("Number of soundings (-)")
    ax.set_title("Total sounding depth increments in GSA dataset")

    #plt.yscale('log')
    #ax.grid(True, which="both", axis='y', ls="-", c=(.9,.9,.9))

    plt.show()


def print_report( increments, counts ):
    print('Count summary:')
    for i, c in zip(increments, counts ):
        print( str(i) + ': ' + str(c) )


def count_increments( root ):
    save_path = 'all_counts_gudb.pkl'
    if root=='gsa_dataset': save_path = 'counts.pkl'
    tsg = training_set_generator( root=root, save_file_path=save_path )

    if not tsg.has_saved_data(): # short circuit
        if False:
            print( 'no saved data found' )
            exit()

        tsg.load_data()
        tsg.parse_snd_files()
        tsg.save_results( multiple_saves=True )
    else:
        tsg.data_from_file()
        #tsg.parse_snd_files() # remove
        #tsg.save_results( multiple_saves=True ) # remove

    used_increments = {}
    checker = m_checker.method_checker()

    for file in tsg.files:
        if file.soundings['tot']: # only check tots
            depths = file.soundings['tot'][0].data[0]
            most_common_freq = checker.calc_most_common_increment( depths )

            if most_common_freq in used_increments:
                used_increments[most_common_freq] += 1
            else: used_increments[most_common_freq] = 1

    increments = list(used_increments.keys())
    increments.sort()

    counts = []
    for i in increments:
        counts.append(used_increments[i])
    return increments, counts, tsg


def plot_points( tsg ):
    my_map = map_norway()
    
    ax = my_map.get_ax()
    fig = my_map.get_fig()
    x, y = [], []

    for file in tsg.files:
        if file.soundings['tot']:
            x.append( file.utm_coords['x'] )
            y.append( file.utm_coords['y'] )
    
    print(len(x))

    my_map.add_points( x, y, s=5, c=(1,0,0) )
    fig.set_size_inches( 14.2, 20 )
    ax.set_xlim( -110000, 1140000 )
    ax.set_ylim( 6370000, 8010000 )
    my_map.show( fullscreen=False )


if __name__=='__main__':
    roots = [ 'gsa_dataset', 'C:\\GuDb_data' ] # ['00:28/00:34', '11:08/9:20'] sek

    increments, counts, tsg = count_increments( roots[1] )

    if True:
        plot_points( tsg )
    
    print_report( increments, counts )
    plot_increment_counts( increments, counts )