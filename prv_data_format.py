import os
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt


# Class written to parse the prv file format.
# Important as it is used to exrtact curfc for the sensitivity study

class prv():
    '''Class for organizing index lab data'''
    def __init__( self, raw_file, f_name ):

        self.f_name = f_name
        self.raw_def = self.decode_and_sanitize( raw_file )

        self.id_init_char = '@'
        self.d_lims = [np.inf, -np.inf]

        self.sample_id = {} # d: (id, d_from, d_to )

        self.w = {} # d: w ( % )
        self.wp = {} # d: w_P ( % )
        self.wl = {} # d: w_L ( % )
        self.ip = {} # d: (I_p (%), w_p)

        self.fc = {} # d: c_ufc (kPa)
        self.fcr = {} # d: c_urfc (kPa)
        self.st = {} # d: S_t (-)

        self.uc = {} # d: ( c_uuc (kPa), eps )
        self.gamma = {} # d: gamma ( kN/m³ )

        self.gl = {} # d: organic ( % )

        self.desc = {} # d: organic ( % )

        self.parse()


    def parse( self ):
        data = self.raw_def.split('\n*\n')[1]
        data_lines = data.split('\n')

        s_id_last = self.id_init_char
        d_top, d_bottom = 0, 0

        for d_line in data_lines:
            if len(d_line)<3: continue # no data
            if '99999' in d_line: continue # no relevant information added

            # get all data from line
            res = self.split_line( d_line )

            # validate -> corruption can offset columns
            if not all( isinstance(r, (int, float)) for r in res[2:11] ): continue

            # unpack
            s_id, s_symbol, d, w, wp, wl, fc, fcr, uc, uce, gamma, gl, alignment, txt = res

            self.d_lims[0] = min( self.d_lims[0], d )
            self.d_lims[1] = max( self.d_lims[1], d )

# sample IDs
            # first sample
            if s_id_last==self.id_init_char: 
                d_top = d
                s_id_last=s_id

            if s_id==s_id_last: # working within same sample
                d_bottom = d
            else: # start new sample
                self.sample_id[d_top] = (s_id_last, d_top, d_bottom)
                s_id_last, d_top, d_bottom = s_id, d, d # init for next

            # w & attenberg limits
            if w>0:
                self.w[d] = w # overwrites existing
            if wp>0:
                self.wp[d] = wp
            if wp>0:
                self.wl[d] = wl
            if wp>0 and wl>0:
                self.ip[d] = (wl-wp, wp) # keep starting point

            # fall cone test
            if fc>0:
                self.fc[d] = fc
            if fcr>0:
                self.fcr[d] = fcr
            if fc>0 and fcr>0:
                self.st[d] = fc/fcr

            # uniaxial compression test
            if uc>0:
                self.uc[d] = ( uc, uce )

            # organic content
            if gl>0:
                self.gl[d] = gl

            # soil unit weight
            if gamma>0:
                self.gamma[d] = gamma

            # material description
            if txt!='':
                self.desc[d] = ( txt, alignment )

        # close last sample
        self.sample_id[d_top] = ( s_id_last, d_top, d_bottom )


    def split_line( self, raw_line ):
        d_space = raw_line[9:10] # two types of prv files found in set

        if d_space=='.': # less common prv type
            t_breaks = [0,2,6,12,18,24,30,35,40,45,48,53]
            gl = 0 # missing
            txt = '' if len(raw_line)<56 else raw_line[55:]
            alignment = '' if txt=='' else raw_line[52:55]
            if txt !='':
                a=1

        else:
            t_breaks = [0,3,10,16,22,28,34,39,44,49,52,57]
            gl = raw_line[57:61]
            txt = '' if len(raw_line)<65 else raw_line[64:]
            alignment = '' if txt=='' else raw_line[61:64]

        r = []
        for i in range(len(t_breaks)-1):
            r.append( self.assign_type(raw_line[t_breaks[i]:t_breaks[i+1]].strip()) )

        r.append( self.assign_type(gl) )
        r.append( self.assign_type(alignment) )
        r.append( self.assign_type(txt) )

        return r


    def assign_type( self, some_str ): # tries to return numerics as numbers
        try:
            return float(some_str)
        except:
            return some_str


    def has_data( self ):
        if self.d_lims[1]>20: return False # weed out those too deep

        for var_name, value in vars( self ).items():
            if var_name not in ['w','wp','wl','ip','fc','fcr','st','uc','gamma','gl','desc']: continue # only results
            if isinstance( value, dict ) and value:
                return True
        return False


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


    def plot( self, extra_fig=False ):
        self.plot_params = {
            'y_lims': [0,20],
            'x_lims': [(0,5), (0,None), (None,None), (0,None), (0,None)],
            'ax_y_label': 'Depth (m)',
            'ax_x_label': ['Position:', 
                         'Water content (%)\n', 
                         r'$\gamma$' + ' ' + r'$( \frac{kN}{m^3} )$' + '\n', 
                         r'$c_u$' + ' (kPa)\n', 
                         r'$S_t$' + ' (-)\n'],
            'tick_f_size': 14,
            'ax_l_f_size': 14,
            'dy': 0.1,
            'dx': 1.5,
            'm_size': 8,
        }

        self.c = { 
            'black':(0/255,0/255,0/255),
            'grey': (130/255,130/255,130/255),
            'white':(255/255,255/255,255/255),
            'blue':(0/255,142/255,194/255),
            'red':(237/255,28/255,46/255),
            'green':(93/255,184/255,46/255),
            'orange':(255/255,150/255,0/255),
            }


        if extra_fig:
            self.fig, self.axs = plt.subplots( 1, 6, figsize=(16,9), gridspec_kw={'width_ratios': [3, 3, 1, 1, 3, 1]}, tight_layout=True, sharey=True )
            self.plot_params['x_lims'] = [ (None,None) ] + self.plot_params['x_lims']
            self.plot_params['ax_x_label'] = [''] + self.plot_params['ax_x_label']
        else:
            self.fig, self.axs = plt.subplots( 1, 5, figsize=(14,9), gridspec_kw={'width_ratios': [3, 1, 1, 3, 1]}, tight_layout=True, sharey=True )

        n_extra = int(extra_fig)

        s_from, s_to = 4.5,4.9
        for s in self.sample_id: # draw samples            
            sn, yf, yt = self.sample_id[s]
            if yt-yf>1.5: 
                print('\n')
                print(self.f_name)
                
                #continue
            xs = [ s_from,s_from,s_to,s_to,s_from,s_to ]
            ys = [ yf, yt, yt, yf, yf, yt ]
            self.axs[0 + n_extra].plot( xs,ys, c=(0,0,0), lw=1)

            t = self.axs[0 + n_extra].text( (s_from+s_to)/2,(yf+yt)/2, int(sn), fontsize=7, c=(0,0,0), horizontalalignment='center', verticalalignment='center')
            t.set_bbox( dict(boxstyle='square,pad=0', fc=(1,1,1), ec=(1,1,1), alpha=1, zorder=11) )

        # analysis results (txt)
        
        self.add_desc( self.desc, self.axs[0 + n_extra])

        # water contents
        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.w.items() }
        self.axs[1 + n_extra].plot( px,py, c=self.c['grey'], marker='o', mfc=self.c['blue'], mec=self.c['black'], lw=1, ls='--', ms=self.plot_params['m_size'], zorder=2, clip_on=False)

        # attenberg limits
        for k,v in self.wp.items(): # w_p
            self.axs[1 + n_extra].plot( [v]*2,[k+self.plot_params['dy'],k-self.plot_params['dy']], c=self.c['black'], lw=1,zorder=1)
            if k not in self.ip:
                self.axs[1 + n_extra].plot( [v, v+self.plot_params['dx']],[k,k],c=self.c['black'], lw=1,zorder=1)
        
        for k,v in self.wl.items(): # w_l
            self.axs[1 + n_extra].plot( 
                [v]*2,[k+self.plot_params['dy'],k-self.plot_params['dy']], c=self.c['black'], lw=1,zorder=1)
            if k not in self.ip:
                self.axs[1 + n_extra].plot( [v-self.plot_params['dx'], v],[k,k], c=self.c['black'], lw=1, zorder=1)

        for k, (ip_range, wp) in self.ip.items(): # I_p lines
            self.axs[1 + n_extra].plot( [wp, wp+ip_range],[k,k], c=self.c['black'], lw=1,zorder=1)

        # soil unit weight
        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.gamma.items() }
        self.axs[2 + n_extra].plot( px,py, c=self.c['grey'], marker='o', mfc=self.c['grey'], mec=self.c['black'], ms=self.plot_params['m_size'], lw=1, ls='--', zorder=2, clip_on=False)

        # undrained shear strength
        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.fc.items() }
        self.axs[3 + n_extra].plot( px,py, marker='v', mfc=self.c['white'], mec=self.c['black'], ls='None', ms=self.plot_params['m_size'], label='Fall Cone (FC)', zorder=2, clip_on=False)

        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.fcr.items() }
        self.axs[3 + n_extra].plot( px,py, marker='v', mfc=self.c['black'], mec=self.c['black'], ls='None', ms=self.plot_params['m_size'], label='FC - remolded', zorder=2, clip_on=False)

        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.fcr.items() if v<0.5 }
        self.axs[3 + n_extra].plot( px,py, marker='v', mfc=self.c['red'], mec=self.c['black'], ls='None', ms=self.plot_params['m_size'], label='Quick clay', zorder=3, clip_on=False)


        px, pxv, py  = [], [], []
        { (px.append(uc), pxv.append(eps), py.append(k)) for k, (uc, eps) in self.uc.items() }
        pxv = [ (-p/20)*360 for p in pxv ]
        
        self.axs[3 + n_extra].plot( px,py, marker='o', mfc=self.c['white'], mec=self.c['black'], ls='None', ms=self.plot_params['m_size'], label='Unconfined compr.', zorder=3, clip_on=False)

        for some_uc, some_ang, some_d in zip( px, pxv, py ):
            t = mpl.markers.MarkerStyle(marker=2)
            t._transform = t.get_transform().rotate_deg(some_ang)
            self.axs[3 + n_extra].scatter( (some_uc), (some_d), s=self.plot_params['m_size']*10, c=[self.c['black']], marker=t )

        # sensitivity
        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.st.items() }
        self.axs[4 + n_extra].plot( px,py, marker='o', mfc=self.c['grey'], mec=self.c['black'], ms=self.plot_params['m_size'], ls='None', label=r'$S_t<30$', zorder=4, clip_on=False) # grey points
        self.axs[4 + n_extra].plot( px,py, c=self.c['grey'], ls='--', zorder=3)
        px, py = [], []
        { (px.append(v), py.append(k)) for k, v in self.st.items() if v>=30 }
        self.axs[4 + n_extra].plot( px,py, marker='o', mfc=self.c['red'], mec=self.c['black'], ms=self.plot_params['m_size'], ls='None',label=r'$S_t≥30$', zorder=4, clip_on=False) # red points
        self.axs[4 + n_extra].plot( [30]*2,self.plot_params['y_lims'], c=self.c['red'], lw=1, ls='--', label=r'$S_t=30$', zorder=1, clip_on=False ) # red line st=30
        self.axs[4 + n_extra].plot( [8]*2,self.plot_params['y_lims'], c=self.c['orange'], lw=1, ls='--', label=r'$S_t=8$', zorder=1, clip_on=False ) # orange line st=8

        self.format_axs( n_extra )
        if not extra_fig: plt.show()


    def add_desc( self, desc, ax):
        for k,v, in desc.items():
            main, descriptive, rest = self.interp_desc( v )
            ax.text(.25,k,v[0])


    def plot_show( self ):
        plt.show()


    def get_fig_ax( self ):
        return self.fig, self.ax


    def interp_desc( self, some_desc ):
        first, rest = some_desc.split( '   ', maxsplit=1 )

        main = first.captialize() if self.is_main_desc( first, 0.9 ) else ''
        some_desc 

        return # main, descriptive, rest

    def is_main_desc( self, some_desc, p ):
        comparison = some_desc.upper()

        n=0
        for a, b in zip(some_desc, comparison):
            if a==b: n+=1
        
        return n/len(some_desc) >= p



    def format_axs( self, n_extra ):
        p_par = self.plot_params

        for s_loc in ['right', 'top', 'bottom']: self.axs[0 + n_extra].spines[s_loc].set_visible(False)
        self.axs[0].set_ylabel( p_par['ax_y_label'], fontsize=p_par['ax_l_f_size'] )
        self.axs[0].tick_params(axis='y', labelleft=True, left=True)

        for i, ax in enumerate(self.axs):            
            ax.yaxis.set_ticks(np.arange(p_par['y_lims'][0], p_par['y_lims'][1]+1e-2, 5))

            ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False, labelsize=p_par['tick_f_size'])
            ax.xaxis.set_label_position('top')

            ax.set_ylim( p_par['y_lims'][1], p_par['y_lims'][0] ) # inverted
            if p_par['x_lims'][i][0] is not None:
                ax.set_xlim( left=p_par['x_lims'][i][0] )
            if p_par['x_lims'][i][1] is not None:
                ax.set_xlim( right=p_par['x_lims'][i][1] )

            # position name
            if 'pos' in p_par['ax_x_label'][i].lower():
                p_par['ax_x_label'][i] += ' ' + os.path.basename(self.f_name.replace('.PRV','').replace('.prv',''))
            p_par['ax_x_label'][i] +='\n\n'

            ax.set_xlabel(p_par['ax_x_label'][i], fontsize=p_par['ax_l_f_size'] )

            if i<=(0+n_extra):
                ax.tick_params(axis='x', labeltop=False, top=False)
            else:
                ax.tick_params(axis='y', labelleft=False, left=False)

            if i!=(0+n_extra):                
                ax.grid()
                if i>2+n_extra: ax.legend( )#fontsize=p_par['tick_f_size'])
