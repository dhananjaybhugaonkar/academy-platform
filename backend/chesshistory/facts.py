"""All words and facts of the "History of chess" pages.

The facts were checked on 2027-01-02 with the pages in SOURCES. Books do not agree about everything,
so the texts say "about" and "probably" where nobody knows for sure. When you change something,
check it first, and keep the years as numbers, because the pages calculate with them.
"""

# The chapters, in the order people read them: page, word on the tab, title, picture, one line.
CHAPTERS = [
    ('start', 'Beginning', 'The history of chess', 'scroll-text', ''),
    ('journey', 'Journey', 'The journey of chess', 'globe',
     'Follow the game on a map, from India to the whole world.'),
    ('rules', 'Old rules', 'How the pieces changed', 'crown',
     'The queen was once one of the weakest pieces. Try the old moves on a board.'),
    ('champions', 'Champions', 'World champions', 'trophy',
     'Who was the champion when you were born? Choose a year and see.'),
    ('games', 'Famous games', 'Famous games', 'play',
     'Play through five games that people still talk about, move by move.'),
    ('grains', 'The grains', 'The king and the grains', 'sparkles',
     'An old story about a king, a chess board and far too many grains of wheat.'),
    ('computers', 'Computers', 'Chess and computers', 'bot',
     'From a machine with a person inside to programs that no human can beat.'),
    ('quiz', 'Quiz', 'History quiz', 'circle-question-mark',
     'Ten questions about these pages. How many do you know?'),
]

# The four parts of an old army, and the pieces they became.
ARMY = [
    ('Foot soldiers', 'Pawns', 'wp'),
    ('Horses', 'Knights', 'wn'),
    ('Elephants', 'Bishops', 'wb'),
    ('Chariots', 'Rooks', 'wr'),
    ('The king', 'King', 'wk'),
    ('His adviser', 'Queen', 'wq'),
]

# The stops on the map: when, place, longitude, latitude, title and text. The number before the title
# is the earlier stop (counted from 0) from which the game came. None means that no line is drawn.
JOURNEY = [
    ('About 600', 'India', 80, 26.5, None, 'A game of four armies',
     'Chess begins in India as chaturanga. The pieces are foot soldiers, horses, elephants and chariots, '
     'a king and his adviser. Nobody knows who invented it, and books do not agree about the year.'),
    ('About 600', 'Persia', 53, 32, 0, 'Shah mat!',
     'In Persia, the Iran of today, the game is called chatrang. Players call "Shah!" when they attack the '
     'king, and "Shah mat" when he is helpless. Say it fast: check, checkmate!'),
    ('After 650', 'Baghdad', 44.4, 33.3, 1, 'Books about chess',
     'The Arab world learns the game and calls it shatranj. The best players write books about it, with '
     'openings and puzzles.'),
    ('9th century', 'Russia', 31.3, 58.5, 1, 'To the north',
     'The game also travels north. People in Russia probably play it in the ninth century.'),
    ('10th century', 'Spain', -4.8, 37.9, 2, 'Into Europe',
     'With the Arabs the game comes to Spain, and at about the same time to Italy. Around the year 1000 '
     'people play it in all of Europe.'),
    ('12th century', 'Isle of Lewis', -7, 58.2, None, 'Kings of walrus tusk',
     'The Lewis chessmen are small kings, queens and warriors, carved from walrus tusks, probably in Norway. '
     'They were found on this Scottish island in 1831.'),
    ('1475', 'Valencia', -0.4, 39.5, None, 'The strong queen',
     'In Spain the queen and the bishop get the moves that we know today. Games become much faster. The oldest '
     'known game with the new queen comes from Valencia.'),
    ('1849', 'London', -0.1, 51.5, None, 'One set for everybody',
     'A shop in London sells a new, simple chess set. It is named after the master Howard Staunton, and '
     'tournaments still use this shape. Two years later London has the first international tournament.'),
    ('1924', 'Paris', 2.35, 48.85, None, 'One family',
     'Players from many countries start FIDE, the world chess federation, in Paris on 20 July 1924. '
     'Every year, 20 July is International Chess Day.'),
    ('2024', 'Chennai', 80.3, 13.1, None, 'Back in India',
     'Gukesh Dommaraju from Chennai becomes world champion at 18. In the long line of champions since 1886, '
     'nobody was younger.'),
    ('2026', 'Uzbekistan', 69.2, 41.3, None, 'A new champion',
     'In December 2026, Javokhir Sindarov from Uzbekistan wins the title. He is 21. And the journey goes on, '
     'perhaps with you.'),
]

# The old moves: piece, old name, name of today, the move then, the move now, and what happened.
# "moves" names the old way to move in static/chesshistory/oldmoves.js.
PIECES = [
    ('q', 'Adviser', 'Queen', 'One step on a diagonal. That was all.',
     'Straight and on diagonals, as far as she likes.',
     'The adviser of the king was one of the weakest pieces. In Spain, between 1475 and 1500, the piece '
     'became the strongest of all.'),
    ('b', 'Elephant', 'Bishop', 'A jump of exactly two squares on a diagonal, also over other pieces.',
     'On diagonals, as far as it likes.',
     'An elephant could reach only eight squares of the whole board. The bishop got its long moves together '
     'with the queen.'),
    ('p', 'Foot soldier', 'Pawn', 'One step ahead, also from its first square.',
     'One step ahead, or two from its first square.',
     'Around the year 1300 the pawn in Europe gets its first step of two squares. That makes the start of a '
     'game faster.'),
    ('r', 'Chariot', 'Rook', 'Straight, as far as it likes.', 'Straight, as far as it likes.',
     'The rook has not changed for about 1,400 years. For a long time it was the strongest piece.'),
    ('n', 'Horse', 'Knight', 'The jump in the shape of an L.', 'The jump in the shape of an L.',
     'The knight has not changed for about 1,400 years.'),
    ('k', 'King', 'King', 'One step in every direction.', 'One step in every direction, and castling.',
     'The king still takes small steps. Castling came later, in Europe.'),
]

# World champions: first year, last year (None means today), name, country and a few words.
CHAMPIONS = [
    (1886, 1894, 'Wilhelm Steinitz', 'Austria, later USA', 'The first official champion. He beat Johannes Zukertort.'),
    (1894, 1921, 'Emanuel Lasker', 'Germany', 'Champion for 27 years, longer than anybody else.'),
    (1921, 1927, 'José Raúl Capablanca', 'Cuba', 'He learned the game at the age of four.'),
    (1927, 1935, 'Alexander Alekhine', 'France', 'Famous for his attacks.'),
    (1935, 1937, 'Max Euwe', 'Netherlands', 'A teacher of mathematics.'),
    (1937, 1946, 'Alexander Alekhine', 'France', 'He won the title back, and kept it until he died.'),
    (1948, 1957, 'Mikhail Botvinnik', 'Soviet Union', 'An engineer, and the teacher of later champions.'),
    (1957, 1958, 'Vasily Smyslov', 'Soviet Union', 'He was also a fine singer.'),
    (1958, 1960, 'Mikhail Botvinnik', 'Soviet Union', 'Champion for the second time.'),
    (1960, 1961, 'Mikhail Tal', 'Soviet Union', 'People called him the magician from Riga.'),
    (1961, 1963, 'Mikhail Botvinnik', 'Soviet Union', 'Champion for the third time.'),
    (1963, 1969, 'Tigran Petrosian', 'Soviet Union', 'Almost nobody could break his defence.'),
    (1969, 1972, 'Boris Spassky', 'Soviet Union', 'He played the famous match of 1972 against Bobby Fischer.'),
    (1972, 1975, 'Bobby Fischer', 'USA', 'At 13 he had already played the "Game of the Century".'),
    (1975, 1985, 'Anatoly Karpov', 'Soviet Union', 'Fischer did not come to the match, so Karpov got the title.'),
    (1985, 2000, 'Garry Kasparov', 'Soviet Union, later Russia', 'Champion at 22. In 1997 he played against Deep Blue.'),
    (2000, 2007, 'Vladimir Kramnik', 'Russia', 'He beat Kasparov without losing a single game.'),
    (2007, 2013, 'Viswanathan Anand', 'India', 'The first grandmaster and the first champion from India.'),
    (2013, 2023, 'Magnus Carlsen', 'Norway', 'He gave up the title, although nobody had beaten him.'),
    (2023, 2024, 'Ding Liren', 'China', 'The first man from China with this title.'),
    (2024, 2026, 'Gukesh Dommaraju', 'India', 'Champion at 18, younger than anybody else in this list.'),
    (2026, None, 'Javokhir Sindarov', 'Uzbekistan', 'Champion at 21, since December 2026.'),
]
WOMEN_CHAMPIONS = [
    (1927, 1944, 'Vera Menchik', 'Czechoslovakia, later England', 'The first women\'s champion. She kept the title until she died.'),
    (1950, 1953, 'Lyudmila Rudenko', 'Soviet Union', ''),
    (1953, 1956, 'Elisaveta Bykova', 'Soviet Union', ''),
    (1956, 1958, 'Olga Rubtsova', 'Soviet Union', ''),
    (1958, 1962, 'Elisaveta Bykova', 'Soviet Union', 'Champion for the second time.'),
    (1962, 1978, 'Nona Gaprindashvili', 'Soviet Union (Georgia)', 'The first woman with the title of grandmaster.'),
    (1978, 1991, 'Maia Chiburdanidze', 'Soviet Union (Georgia)', 'Champion at 17.'),
    (1991, 1996, 'Xie Jun', 'China', 'The first champion from China.'),
    (1996, 1999, 'Susan Polgar', 'Hungary', 'The oldest of three famous chess sisters.'),
    (1999, 2001, 'Xie Jun', 'China', 'Champion for the second time.'),
    (2001, 2004, 'Zhu Chen', 'China', ''),
    (2004, 2006, 'Antoaneta Stefanova', 'Bulgaria', ''),
    (2006, 2008, 'Xu Yuhua', 'China', ''),
    (2008, 2010, 'Alexandra Kosteniuk', 'Russia', ''),
    (2010, 2012, 'Hou Yifan', 'China', 'Champion at 16, the youngest ever.'),
    (2012, 2013, 'Anna Ushenina', 'Ukraine', ''),
    (2013, 2015, 'Hou Yifan', 'China', 'Champion for the second time.'),
    (2015, 2016, 'Mariya Muzychuk', 'Ukraine', ''),
    (2016, 2017, 'Hou Yifan', 'China', 'Champion for the third time.'),
    (2017, 2018, 'Tan Zhongyi', 'China', ''),
    (2018, None, 'Ju Wenjun', 'China', 'She has won the title five times.'),
]

# Famous games, as PGN with our own words between { and }.
GAMES = [
    {
        'name': 'The Opera Game', 'year': 1858, 'place': 'Paris',
        'white': 'Paul Morphy', 'black': 'Duke Karl of Brunswick and Count Isouard',
        'text': 'Two noblemen invite the best player of the time to the opera, and play against him together '
                'during the show. Morphy needs only 17 moves.',
        'moves': '1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 {White has two pieces in play '
                 'and already looks at f7.} Nf6 7. Qb3 {One move, two threats: f7 and b7.} Qe7 8. Nc3 c6 9. Bg5 '
                 '{White brings out one piece after another. Most black ones are still asleep.} b5 10. Nxb5 {White gives a '
                 'knight to open the way to the king.} cxb5 11. Bxb5+ Nbd7 12. O-O-O {Castling brings the rook '
                 'to the open file at once.} Rd8 13. Rxd7 {A rook for a knight, and the next rook is ready.} '
                 'Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7 16. Qb8+ {The queen! Black has to take her.} Nxb8 17. Rd8# '
                 '{Checkmate with a rook and a bishop, the last two attackers.} 1-0',
    },
    {
        'name': 'The Immortal Game', 'year': 1851, 'place': 'London',
        'white': 'Adolf Anderssen', 'black': 'Lionel Kieseritzky',
        'text': 'A friendly game during the first international tournament. White gives away a bishop, both '
                'rooks and the queen, and wins with what is left. Black gave up before the last move; here '
                'you can see how it would end.',
        'moves': '1. e4 e5 2. f4 {The King\'s Gambit: White offers a pawn for a fast start.} exf4 3. Bc4 Qh4+ '
                 '4. Kf1 b5 5. Bxb5 Nf6 6. Nf3 Qh6 7. d3 Nh5 8. Nh4 Qg5 9. Nf5 c6 10. g4 Nf6 11. Rg1 {White lets '
                 'the bishop go, and hunts the queen.} cxb5 12. h4 Qg6 13. h5 Qg5 14. Qf3 Ng8 15. Bxf4 Qf6 '
                 '16. Nc3 Bc5 17. Nd5 {Every white piece looks at the black king.} Qxb2 18. Bd6 {Now Black can '
                 'take both rooks.} Bxg1 19. e5 {A quiet pawn move: it closes the way back for the black queen.} '
                 'Qxa1+ 20. Ke2 Na6 21. Nxg7+ Kd8 22. Qf6+ {The queen goes too!} Nxf6 23. Be7# {Checkmate with '
                 'three small pieces.} 1-0',
    },
    {
        'name': 'The Game of the Century', 'year': 1956, 'place': 'New York',
        'white': 'Donald Byrne', 'black': 'Bobby Fischer',
        'text': 'Black is 13 years old. He gives up his queen against one of the best players of the USA, and '
                'wins. Sixteen years later he is world champion.',
        'moves': '1. Nf3 Nf6 2. c4 g6 3. Nc3 Bg7 4. d4 O-O 5. Bf4 d5 6. Qb3 dxc4 7. Qxc4 c6 8. e4 Nbd7 9. Rd1 '
                 'Nb6 10. Qc5 Bg4 11. Bg5 Na4 {A surprise. The knight offers itself to open the lines to the '
                 'white king.} 12. Qa3 Nxc3 13. bxc3 Nxe4 14. Bxe7 Qb6 15. Bc4 Nxc3 16. Bc5 Rfe8+ 17. Kf1 Be6 '
                 '{The famous move. Fischer leaves his queen where White can take her.} 18. Bxb6 Bxc4+ {Now '
                 'the bishop and the knight give one check after another.} 19. Kg1 Ne2+ 20. Kf1 Nxd4+ 21. Kg1 '
                 'Ne2+ 22. Kf1 Nc3+ 23. Kg1 axb6 '
                 '24. Qb4 Ra4 25. Qxb6 Nxd1 {Black has a rook and two bishops for his queen: more than '
                 'enough.} 26. h3 Rxa2 27. Kh2 Nxf2 28. Re1 Rxe1 29. Qd8+ Bf8 '
                 '30. Nxe1 Bd5 31. Nf3 Ne4 32. Qb8 b5 33. h4 h5 34. Ne5 Kg7 35. Kg1 Bc5+ 36. Kf1 Ng3+ 37. Ke1 '
                 'Bb4+ 38. Kd1 Bb3+ 39. Kc1 Ne2+ 40. Kb1 Nc3+ 41. Kc1 Rc2# {Checkmate. All black pieces work '
                 'together, and the white queen can only watch.} 0-1',
    },
    {
        'name': 'The oldest modern game', 'year': 1475, 'place': 'Valencia',
        'white': 'Francesc de Castellví', 'black': 'Narcís Vinyoles',
        'text': 'This is the oldest known game with the strong queen of today. Poets wrote it down in a poem '
                'called "Scachs d\'amor", which means "Chess of love".',
        'moves': '1. e4 d5 2. exd5 Qxd5 3. Nc3 Qd8 4. Bc4 Nf6 5. Nf3 Bg4 6. h3 Bxf3 7. Qxf3 e6 8. Qxb7 {The new '
                 'queen is fast: one long diagonal, and a pawn is gone.} Nbd7 9. Nb5 Rc8 10. Nxa7 Nb6 11. Nxc8 '
                 'Nxc8 12. d4 Nd6 13. Bb5+ Nxb5 14. Qxb5+ Nd7 15. d5 exd5 16. Be3 Bd6 17. Rd1 Qf6 18. Rxd5 Qg6 '
                 '19. Bf4 Bxf4 20. Qxd7+ Kf8 21. Qd8# {Checkmate on the back row, more than 550 years ago.} 1-0',
    },
    {
        'name': 'The day the computer won', 'year': 1997, 'place': 'New York',
        'white': 'Deep Blue', 'black': 'Garry Kasparov',
        'text': 'The last game of a match between the world champion and a computer of IBM. Before this game '
                'both have 2½ points.',
        'moves': '1. e4 c6 2. d4 d5 3. Nc3 dxe4 4. Nxe4 Nd7 5. Ng5 Ngf6 6. Bd3 e6 7. N1f3 h6 8. Nxe6 {The '
                 'computer gives a knight. Now the black king stays in the middle.} Qe7 9. O-O fxe6 10. Bg6+ '
                 'Kd8 {The king had to move, so he can never castle.} 11. Bf4 b5 12. a4 Bb7 13. Re1 Nd5 14. Bg3 '
                 'Kc8 15. axb5 cxb5 16. Qd3 Bc6 17. Bf5 exf5 18. Rxe7 Bxe7 19. c4 {Kasparov gives up. For the '
                 'first time a computer wins a match against the world champion.} 1-0',
    },
]

# Chess and computers: year, title, picture and text.
COMPUTERS = [
    ('1770', 'The machine with a secret', 'eye-off',
     'Wolfgang von Kempelen builds "the Turk", a machine that plays chess and wins almost every game. People '
     'are amazed. The secret: a chess master hides inside. A fire destroys the machine in 1854.'),
    ('1950', 'A plan on paper', 'pencil',
     'Claude Shannon writes down how a computer could play chess. He also counts: there are about 10¹²⁰ '
     'possible games. That is a 1 with 120 zeros, and far more than all atoms in the universe that we can see.'),
    ('1997', 'The champion loses', 'trophy',
     'In New York, the computer Deep Blue beats Garry Kasparov by 3½ to 2½. It is the first time that a '
     'computer wins a match against the world champion.'),
    ('2017', 'The program that taught itself', 'brain',
     'AlphaZero gets only the rules, and then plays against itself for nine hours. After that it plays 100 '
     'games against Stockfish 8, one of the best programs: 28 wins, 72 draws and no loss.'),
    ('Today', 'A strong player in your browser', 'bot',
     'Stockfish is free, and it runs on this website, on your own phone or computer. No human can beat it at '
     'full power. So here it can play weaker, and it finds your level.'),
]

# The quiz: question, the right answer, wrong answers, and a few words about it.
QUESTIONS = [
    ('Where did chess begin?', 'India', ['Egypt', 'Greece', 'England'],
     'It was called chaturanga, about 1,400 years ago.'),
    ('What does the old name "chaturanga" mean?', 'Four parts', ['King and queen', 'Black and white', 'Sixty-four squares'],
     'It means the four parts of an army: foot soldiers, horses, elephants and chariots.'),
    ('Which old piece became the bishop?', 'The elephant', ['The horse', 'The chariot', 'The adviser'],
     'The elephant jumped exactly two squares on a diagonal.'),
    ('Where does the word "checkmate" come from?', 'From "Shah mat" in Persia',
     ['From a town in England', 'From an old French song', 'From the name of a player'],
     'It means: the king is helpless.'),
    ('Who stood next to the king before the queen did?', 'His adviser', ['His brother', 'A bishop', 'A second king'],
     'The adviser moved only one step on a diagonal.'),
    ('Where did the queen get her strong moves, around 1475?', 'In Spain', ['In Russia', 'In China', 'In Scotland'],
     'The oldest known game with the new queen comes from Valencia.'),
    ('What are the Lewis chessmen made of?', 'Walrus tusk', ['Gold', 'Glass', 'Chocolate'],
     'They were carved in the twelfth century and found in Scotland in 1831.'),
    ('Which chess set do tournaments use, since 1849?', 'The Staunton set', ['The Lewis set', 'The Paris set', 'The Royal set'],
     'It came out in London in 1849 and is named after the master Howard Staunton.'),
    ('Who was world champion for 27 years?', 'Emanuel Lasker', ['Bobby Fischer', 'Garry Kasparov', 'Magnus Carlsen'],
     'He held the title from 1894 to 1921.'),
    ('What was the secret of the chess machine called "the Turk"?', 'A person was hiding inside',
     ['It had a tiny computer', 'It was moved by magnets from the next room', 'It only played against friends'],
     'The machine was built in 1770, long before the first computer.'),
    ('Who beat world champion Garry Kasparov in 1997?', 'The computer Deep Blue', ['AlphaZero', 'The Turk', 'Bobby Fischer'],
     'The match in New York ended 3½ to 2½.'),
    ('How old was Bobby Fischer in the "Game of the Century"?', '13', ['8', '18', '25'],
     'He gave up his queen and won.'),
    ('Who won the world title in 2024, at the age of 18?', 'Gukesh Dommaraju', ['Garry Kasparov', 'Magnus Carlsen', 'Mikhail Tal'],
     'He comes from Chennai, in the country where chess began.'),
]

WIKI = 'https://en.wikipedia.org/wiki/'
SOURCES = {
    'start': [('History of chess', WIKI + 'History_of_chess'), ('Chaturanga', WIKI + 'Chaturanga')],
    'journey': [
        ('History of chess', WIKI + 'History_of_chess'), ('Lewis chessmen', WIKI + 'Lewis_chessmen'),
        ('Staunton chess set', WIKI + 'Staunton_chess_set'),
        ('World Chess Championship 2026', WIKI + 'World_Chess_Championship_2026'),
    ],
    'rules': [('Shatranj', WIKI + 'Shatranj'), ('Chaturanga', WIKI + 'Chaturanga')],
    'champions': [
        ('World Chess Championship', WIKI + 'World_Chess_Championship'),
        ("Women's World Chess Championship", WIKI + 'Women%27s_World_Chess_Championship'),
    ],
    'games': [
        ('Opera Game', WIKI + 'Opera_Game'), ('Immortal Game', WIKI + 'Immortal_Game'),
        ('The Game of the Century', WIKI + 'The_Game_of_the_Century_(chess)'),
        ("Scachs d'amor", WIKI + 'Scachs_d%27amor'),
        ('Deep Blue versus Garry Kasparov', WIKI + 'Deep_Blue_versus_Garry_Kasparov'),
    ],
    'grains': [('Wheat and chessboard problem', WIKI + 'Wheat_and_chessboard_problem')],
    'computers': [
        ('Mechanical Turk', WIKI + 'Mechanical_Turk'), ('Shannon number', WIKI + 'Shannon_number'),
        ('Deep Blue versus Garry Kasparov', WIKI + 'Deep_Blue_versus_Garry_Kasparov'),
        ('AlphaZero', WIKI + 'AlphaZero'),
    ],
    'quiz': [('History of chess', WIKI + 'History_of_chess')],
}
