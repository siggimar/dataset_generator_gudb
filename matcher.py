import os
import re
import pickle


# Class written to match .RKO files to boreholes pr. project.
#
# Reason being that the GUDB archive does not require same names
# used for boreholes in LABSYS and in GS, giving many mismatches
#
# This class was iteratively adjusted, introducing ad-hoc solutions
# to scrape more data from the GUDB archive. The aim was to go for
# the easiest improvements with the biggest gains.
# after 2-3 days of datamining, the gains with each iteration were
# minimal and the process was terminated.
# 
# This is by no means "pretty code"


class matcher():
    def __init__( self, root, match_path='AUTOGRAF.DBF' ):
        self.root = root
        self.counts = {}
        self._root = os.path.normpath( self.root )
        self.match_path_template = match_path
        self.m_types = {'direct':0,'direct_prefixed':0,'filtered':0, 'filtered_prefixed':0,'unmatched':0}


    def group_match_summarize( self, files ):
        self.group_project_files( files )
        self.match_groups()

        # calc stats for each group
        return self.create_summary()


    def create_summary( self ):
        self.summary = []

        for g in self.groups:
            for file, match in zip( self.groups[g]['file_paths'], self.groups[g]['file_matches'] ):
                if len(match)>0:
                    self.summary.append( (file, os.path.join(self.groups[g]['match_path'], match)) )


    def match_groups( self ):
        for group in self.groups:
            self.find_group_matches( self.groups[group] )

        self.score_match()
        #self.largest_missing()


    def score_match( self ):
        n_files = 0
        n_matches = 0

        for g in self.groups:
            real_matches = [m for m in self.groups[g]['file_matches'] if m!='' ]

            n_files += len( self.groups[g]['file_names'] )
            n_matches += len( real_matches )

        perc = str( round(n_matches/n_files*100, 1) ) + '%'

        print('\nMatched: ' + perc + ' (' + str(n_matches) + '/' + str(n_files) + ')')


    def largest_missing( self ):
        N = 5 # report 

        sorted_keys = sorted(self.counts, key=self.counts.get, reverse=True)[:N]

        print('Project with most missing:')
        for k in sorted_keys:
            print( ' ' + str(self.counts[k]) + ' missing from ' + k )



    def find_group_matches( self, group ):
        pre = group['prefix']
        n = len(pre)

        all_files = os.listdir( group['match_path'] )
        candidates = [c for c in all_files if c[:n]==pre]

        name_matches = self.match_by_name( group, candidates, group['prefix'] )
        
        group['file_matches'] = [] # store matches with group
        for f_id in group['file_names']:
            group['file_matches'].append('')
            if f_id in name_matches:
                group['file_matches'][-1] = name_matches[f_id]
        #self.report_finds( group, name_matches, candidates )


    def match_by_name( self, group, candidates, prefix ):
        name_matches = {}
        lc_cand = [ c.lower() for c in candidates ]

        stop_at = ['15 Nordland_MB', '15 Nordland_LH', '17 Finnmark_H', '17 Finnmark_AM', '17 Finnmark_W']
        if group['group_id'] in stop_at:
            a=1 #hook

        for f in group['file_names']:

            if True: # text manipulations
                f_filtered = self.filter_name( f )
                aliases = self.new_alias( [], f + '.SND', prefix )
                aliases = self.new_alias( aliases, f_filtered + '.SND', prefix )

                # pad numbers with leading zeroes
                padded_num = self.pad_first_num( f_filtered )
                if padded_num != '': aliases = self.new_alias( aliases, padded_num + '.SND', prefix )
                padded_num = self.pad_last_num( f_filtered )
                if padded_num != '': aliases = self.new_alias( aliases, padded_num + '.SND', prefix ) # 59.3%
                # remove leading zeroes
                n_padded_num = self.remove_pads( f_filtered )
                if n_padded_num != '': aliases = self.new_alias( aliases, n_padded_num + '.SND', prefix ) # 59.3% (4301/7247)

                only_H_number = self.remove_H( f )
                if only_H_number != '': aliases.append( prefix + only_H_number + '.SND' ) # 61.5% (4456/7247)


                for i, al in enumerate(aliases):
                    if al.lower() in lc_cand:
                        name_matches[f] = al
                        break
                        #lc_cand.remove( tn )
                        #if i in self.m_types: self.m_types[i] += 1
                        #else: self.m_types[i] = 1

            if True: # splitting by common divider (5.1% increase!)
                if not f in name_matches: # 2180099-16-Hullnr_1009.rko -> 1009.  66.6% (4827/7247) 
                    splitter = 'hullnr'
                    tmp_name = f.lower()
                    tmp_name = tmp_name.replace('hullnr_bpn', splitter)
                    tmp_name = tmp_name.replace('hullnr_bp', splitter)
                    tmp_name = tmp_name.replace('hull', splitter)
    
                    tmp_name = tmp_name.replace('_', '')
                    tmp_name = tmp_name.replace('.', '')
                    tmp_name = tmp_name.replace(',', '')
                    tmp_name = tmp_name.replace(' ', '')
                    tmp_name = tmp_name.split( splitter )[-1] # last element of split
                    tmp_name = tmp_name.strip()

                    c = prefix + tmp_name + '.SND'
                    if c.lower() in lc_cand and tmp_name.isdigit(): #4829
                        name_matches[f] = c
            
            if True: # pattern_matching: position ID prefixed with analysis ID '_ddd_'. 68.2% (4945/7247) (+1.)
                if not f in name_matches:
                    c = prefix + self.pattern_extract( f ) + '.SND'
                    if c != '' and c.lower() in lc_cand: 
                        name_matches[f] = c #
            

        if False: # group matching
            for f in group['file_names']:
                if f not in name_matches:
                # does file belowng to group of files
                    # by name
                    grouped_names = self.find_grouped_names( f, group['file_names'] )
                    # by content
                # for grouped files:
                    # if only one file is added
                        # add other files and link to same SND
            


                pass


        return name_matches

    def find_grouped_names( self, filename, all_files ):
        groups = []
        for f in all_files:
            for tf in all_files:
                if self.same_group( f, tf ): 
                    groups.append( tf ) # will contain f
        return groups


    def same_group( self, file_name1, file_name2 ):
        pattern = r'(.*\d+)-\d+'
        match1 = re.match(pattern, file_name1)
        match2 = re.match(pattern, file_name2)
        if match1 and match2: return match1.group(1) == match2.group(1)
        return False


    def new_alias( self, aliases, alias, prefix ):
        aliases.append(alias)
        aliases.append(prefix+alias)
        return aliases


    def pattern_extract( self, f ):
        pattern = r'^.*?_(\d{1,4})_'
        match = re.match(pattern, f )
        
        if match:
            extracted_text = f[match.end():]
            return extracted_text
        return ''

    def remove_H( self, f ): # H201->201 and H-99->99
        if len(f)>1:
            some_str = f[1:]
            if f.lower()[0]=='h' and some_str.isdigit():
                return some_str
        if len(f)>2:
            some_str = f[2:]
            if f.lower()[:2]=='h-' and some_str.isdigit():
                return some_str
        return ''

    def pad_first_num( self, f ):
        match = re.search(r'\d+', f) # first numerical value in string (RegEx)
        if match:
            numerical_value = match.group() # get matched numerical value
        
        # Add a zero before the numerical value
            modified_string = f[:match.start()] + '0' + numerical_value + f[match.end():]
            return modified_string
        return ''

    def pad_last_num( self, f ):
        match = re.search(r'\d+', f[::-1]) # last numerical value in string (RegEx) 
        if match: 
            numerical_value = match.group() # matched numerical value and reversed position
            reversed_position = len(f) - match.end()
            modified_string = f[:reversed_position] + '0' + numerical_value + f[reversed_position + len(numerical_value):]
            return modified_string
        return ''


    def remove_pads( self, f ):
        def remove_zeros(match):
            return match.group('prefix') + str(int(match.group('number')))

        modified_string = re.sub(r'(?P<prefix>\D)0+(?P<number>\d+)', remove_zeros, f)
        if len(modified_string)<len(f): return modified_string
        return ''


    def report_finds( self, group, name_matches, candidates  ):
        n_f = len( group['file_names'] )
        n_m = len( name_matches )
        matches = round(n_m/n_f * 100, 2)
        unmatched = [ f for f in group['file_names'] if f not in name_matches.keys() ]

        overview = group['group_id'].ljust(25, ' ' )
        overview += ('-  matched: ' + str(matches) + '%').ljust(20, ' ' )
        overview += ('(' + str(n_m) + '/' + str(n_f) + ')').ljust(9, ' ' )
        self.counts[group['group_id']] = (n_f-n_m)


        print( overview )
        if matches<100 and False:
            print('Unmatched files:\n')
            for u in unmatched:
                print( '  ' + u )
            print( 'candidates:' )
            print( candidates )

        pass


    def filter_name( self, f ):

        # strings get replaced with '',  ordering very important
        exclude = [ # without: 194 ( 2.7% )
            'Hullnr_BPN', # added
            'Hullnr_BP', # added
            'Hullnr', # 3201 ( 44.2% )
            'Hull', # 4086 ( 56.4% )
            'Fd368a', # 4097 56.5%
            'E18_Bommestad_-_Sky', # 4106 56.7%
            'Rv 7 Ramsrud-Kjeldsbergs med hullnr.',
            'Rv 7 Ramsrud-Kjeldsbergs med hullnummer', # 4106 56.7% -> useless
            'Rv_23_Linnes_E-18 ',
            'Hole_bru-Bergerud',
            'Rv._115_Vamma_-_Ringnesdalen',
            'Fv._455_Buskogen_-_Alshus',
            'B333A',
            'Cd905',
            'Cd813a',
            'Cd813b',
            'Cd905',
            'Fv._260_GSV_Frogner_bru',
            'Rv._3_LA,ten_-_Elverum',
            '4053601-',
            '-Teiglandsberget',
            '3022404',
            'Rv550_Syreflot',
            'Rv542',
            'Gjernesveien',
            'Bu-Brimnes',
            'Myrkdalen',
            '4006106F',
            '023343',
            'Td_Fv659_Nordoyvegen',
            'Ud_Fv_680_Rovatnet',
            '308A',
            '0424010Finneidfjordnr.',
            '50456-H',
            'Skåtsmyra-Åvik',
            'Skåtsmyra-Åkvik',
            'W893a', # 4221 58.2%
            '5080-0',
            'Storforshei',
            'N50031',
            'Majahaug-Flyum',
            'N50194',
            'N50113',
            'N50155Grane',
            'Trofors',
            'Åsen-Torvet',
            'Rv78',
            'Leirfjord',
            '9914004',
            '50260 H',
            'Storforshei',
            'N50192',
            'Raudfjellforsen-Krokstrand',
            'Hattfjelldal',
            'E6-Reinforshei-Rosvoll',
            '50027 H',
            'N50227',
            '50027 H',
            'Wh-73-05 Hull',
            '50027 H',
            'N50124',
            'W889A',
            'Sætervika',
            'X1018',
            '0606001', #4291 59.2%

            'kornkurver'
            'Kornkurve',
            'kornfordeling',
            'kornfo',
            'Korngradering',
            'Korngraderin',
            'Kgr'
            'serie',
            'geoplott',
            'geosuite',
            ' nr ',
            'Nr.',
            ' til ',
            ' stk ',
            'skjema',
            '',
            '',
            'Kopi av',
            'poseprove',
            '54mm',
            '(',
            ')',
            'RKO', #4247 58.6% 
            #'Pr.',
            #'Profil',
            ]


        rem_prefix_suffix = ['_', '-', ' ', '.', ',']

        tmp_f = f
        for exc in exclude:
            tmp_f = tmp_f.replace( exc,'' )

        while True: # remove prefixes/suffixes
            if len(tmp_f)!=0 and tmp_f[0] in rem_prefix_suffix:
                tmp_f = tmp_f[1:] # all but first
                continue # restart
            if len(tmp_f)!=0 and tmp_f[-1] in rem_prefix_suffix:
                tmp_f = tmp_f[:-1] # all but last
                continue
            break

        if ( len(f)>len(tmp_f) ) and False:
            print( 'filtered: ' + f + ' --> ' + tmp_f )
            a=1

        return tmp_f


    def group_project_files( self, files ):
        self.groups = {}
        stack_files = [ f for f in files if '\\stack\\' in f.lower() ]  
        other_files = [ f for f in files if f not in stack_files ]

        for f in files:
            f_prefix = self.calc_prefix( f )
            f_match_path = self.calc_match_path( f )
            folder, file_name, base_name, extension = self.path_components( f )
            region = self.region_from_path( f )

            g_id = region + '_' + f_prefix

            if g_id not in self.groups:
                self.groups[g_id] = {
                    'group_id': g_id,
                    'match_path': f_match_path,
                    'file_names': [ base_name ],
                    'file_paths': [ f ],
                    'prefix': f_prefix
                }
            else:
                self.groups[g_id]['file_names'].append( base_name )
                self.groups[g_id]['file_paths'].append( f )


    def calc_match_path( self, file_path ): # <root>\\<region path>'\\AUTOGRAF.DBF'
        regional_folder = self.region_from_path( file_path )
        match_path = os.path.join( self._root, regional_folder, self.match_path_template )
        return match_path


    def region_from_path( self, file_path ): # returns region folder name ( eg. '01 Aust-Agder' )
        f_path = os.path.normpath( file_path )
        rel_path = f_path.replace( self._root,'' )
        return rel_path.split(os.sep)[1] # 0: empty string


    def calc_prefix( self, file_path ): # returns GUDB assigned prefix A/BE/AC/...
        folder, file_name, base_name, extension = self.path_components( file_path )
        prefix = ''

        if '.doc\\boreholes\\' in file_path.lower():
            prefix = self.split_by_first_numeric( file_name )

        if len(prefix)==0:
            prefix = self.short_ucase_folder( folder )

        if len(prefix)==0:
            a=1 # could not find it...

        return prefix


    def path_components( self, full_path ):
        folder, filename = os.path.split( full_path )
        base_name, extension = os.path.splitext( filename )

        return folder, filename, base_name, extension


    def split_by_first_numeric( self, f_name ):
        match = re.search( r'\d', f_name )
        if match: return f_name[:match.start()]
        return ''


    def short_ucase_folder( self, folder ):
        path = os.path.normpath(folder)
        path_components = path.split(os.sep)[1:] # drop drive letter

        for comp in path_components:
            if comp.isalnum() and comp==comp.upper() and len(comp)<5:
                return comp
        return ''


if __name__=='__main__':
    root = 'C:\\GuDb_data'
    with open( 'rko_f_names.pkl' , 'rb' ) as f:
        rko_list = pickle.load( f )

    if True: # name analysis
        k=0
        for i, rko in enumerate( rko_list ):
                print( rko )
                if i>0 and i%20==0:
                    k += 1
                    if k>0: dummy = input( 'Press enter to continue...    (' + str(k) + ')'  )
                    #os.system( 'pause' )
        exit()
    m = matcher( root )
    m.group_match_summarize( rko_list )
    a = 1