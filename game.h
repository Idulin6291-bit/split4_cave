#ifndef GAME_H
#define GAME_H

#define MAP_ROWS 10
#define MAP_COLS 16

enum tool {
	hoe,
	axe,
	pickaxe,
	radish_seed,
	pumpkin_seed
};

typedef struct {
	int mapId;
	int row;
	int col;
	int day;
	int energy;
	int maxEnergy;
	int coins;
	int seed;
	int pumpkinSeed;
	int radish;
	int pumpkin;
	int wood;
	int stone;
	int forestUnlocked;
	int task2Done;
	enum tool held;
	int bagOpen;
	int running;
} Game;

extern Game game;

extern char house[MAP_ROWS][MAP_COLS + 1];
extern char farm[MAP_ROWS][MAP_COLS + 1];
extern char forest[MAP_ROWS][MAP_COLS + 1];
extern int growTimer[MAP_ROWS][MAP_COLS];

#define KEY_UP 1072
#define KEY_DOWN 1080
#define KEY_LEFT 1075
#define KEY_RIGHT 1077
#define KEY_F5 1063
#define KEY_F9 1067

void game_init(void);
void game_run(void);
void game_render(void);
int read_key(void);
void game_next_day(void);
void console_clear(void);

int move_handle(int key);
int action_handle(int key);
int extra_handle(int key);

void extra_init(void);
void extra_enter_cave(void);
void extra_leave_cave(void);
void extra_draw_cave(void);
void extra_move_cave(int dr, int dc);
void extra_action_cave(void);
int extra_ore_count(void);
void extra_sell_ore(void);

#endif
