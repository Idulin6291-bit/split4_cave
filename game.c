#include "game.h"

#include <stdio.h>
#include <stdlib.h>
#include <conio.h>
#include <string.h>
#include <windows.h>

Game game;

char house[MAP_ROWS][MAP_COLS + 1] = {
	"################",
	"#..............#",
	"#..B...........#",
	"#..............#",
	"#.....U........#",
	"#...........D..#",
	"#........S.....#",
	"#..............#",
	"#..............#",
	"#######F########"
};

char farm[MAP_ROWS][MAP_COLS + 1] = {
	"################",
	"#..............#",
	"#..xx..xx......#",
	"#..xx..xx......#",
	"#..............#",
	"#....~~~~......#",
	"#..............#",
	"#..............#",
	"#..............#",
	"#######H##W#####"
};

char forest[MAP_ROWS][MAP_COLS + 1] = {
	"################",
	"#..T....T......#",
	"#....T.........#",
	"#.......T......#",
	"#..R.......R...#",
	"#......R.......#",
	"#.T............#",
	"#..............#",
	"#..............#",
	"#######F########"
};

int growTimer[MAP_ROWS][MAP_COLS];

void console_clear(void){
	HANDLE h = GetStdHandle(STD_OUTPUT_HANDLE);
	CONSOLE_SCREEN_BUFFER_INFO csbi;
	CONSOLE_CURSOR_INFO cursor;
	SMALL_RECT win;
	COORD home;
	DWORD cells;
	DWORD written;
	int width;
	int height;

	GetConsoleScreenBufferInfo(h, &csbi);

	width = csbi.srWindow.Right - csbi.srWindow.Left + 1;
	height = csbi.srWindow.Bottom - csbi.srWindow.Top + 1;
	win.Left = 0;
	win.Top = 0;
	win.Right = width - 1;
	win.Bottom = height - 1;
	SetConsoleWindowInfo(h, TRUE, &win);

	GetConsoleScreenBufferInfo(h, &csbi);

	home.X = 0;
	home.Y = csbi.srWindow.Top;
	cells = (DWORD)csbi.dwSize.X * (DWORD)csbi.dwSize.Y;

	fflush(stdout);

	FillConsoleOutputCharacterA(h, ' ', cells, home, &written);
	FillConsoleOutputAttribute(h, csbi.wAttributes, cells, home, &written);
	SetConsoleCursorPosition(h, home);

	cursor.dwSize = 1;
	cursor.bVisible = FALSE;
	SetConsoleCursorInfo(h, &cursor);
}

static void draw_map(void){
	int r;
	int c;
	char tile;

	for(r=0;r<MAP_ROWS;r++){
		for(c=0;c<MAP_COLS;c++){
			if(game.mapId==0){
				tile = house[r][c];
			}else if(game.mapId==1){
				tile = farm[r][c];
			}else{
				tile = forest[r][c];
			}

			if(r==game.row&&c==game.col){
				printf("@");
			}else{
				printf("%c", tile);
			}
		}
		printf("\n");
	}
}

static void draw_status(void){
	if(game.mapId==3){
		printf("【地下洞穴】 视野有限，小心鬼   矿石 %d\n",
			   extra_ore_count());
	}

	printf("第 %d 天   体力 %d/%d   金币 %d   木材 %d   石块 %d\n",
		   game.day, game.energy, game.maxEnergy,
		   game.coins, game.wood, game.stone);
	printf("萝卜种子 %d   南瓜种子 %d   萝卜 %d   南瓜 %d\n",
		   game.seed, game.pumpkinSeed, game.radish, game.pumpkin);
	printf("F5存档  F9读档\n");
}

static void draw_held(void){
	printf("手持: ");
	if(game.held==hoe){
		printf("锄头\n");
	}else if(game.held==axe){
		printf("斧头\n");
	}else if(game.held==pickaxe){
		printf("镐子\n");
	}else if(game.held==radish_seed){
		printf("萝卜种子\n");
	}else{
		printf("南瓜种子\n");
	}
}

static void draw_bag(void){
	printf("===== 背包 =====\n");
	printf("1 锄头\n");
	printf("2 斧头\n");
	printf("3 镐子\n");
	printf("4 萝卜种子 x%d\n", game.seed);
	printf("5 南瓜种子 x%d\n", game.pumpkinSeed);
	printf("6 萝卜 x%d\n", game.radish);
	printf("7 南瓜 x%d\n", game.pumpkin);
	printf("8 木材 x%d\n", game.wood);
	printf("9 石块 x%d\n", game.stone);
	printf("10 矿石 x%d\n", extra_ore_count());
	printf("按 ↑/↓ 切换手持，e吃萝卜，r吃南瓜，按 b 关闭\n");
}

void game_init(void){
	game.mapId = 0;
	game.row = 8;
	game.col = 7;
	game.day = 1;
	game.energy = 30;
	game.maxEnergy = 30;
	game.coins = 80;
	game.seed = 4;
	game.pumpkinSeed = 4;
	game.radish = 0;
	game.pumpkin = 0;
	game.wood = 0;
	game.stone = 0;
	game.forestUnlocked = 0;
	game.task2Done = 0;
	game.held = hoe;
	game.bagOpen = 0;
	game.running = 1;

	memset(growTimer, 0, sizeof(growTimer));
	extra_init();
}

int read_key(void){
	int k = _getch();

	if(k==0||k==224){
		k = _getch();
		return 1000 + k;
	}
	return k;
}

void game_next_day(void){
	int r;
	int c;

	game.day++;
	game.energy = game.maxEnergy;

	for(r=0;r<MAP_ROWS;r++){
		for(c=0;c<MAP_COLS;c++){
			if(farm[r][c]=='g'||farm[r][c]=='p'){
				growTimer[r][c] = growTimer[r][c] - 1;
				if(growTimer[r][c]<=0){
					if(farm[r][c]=='g'){
						farm[r][c] = 'G';
					}else{
						farm[r][c] = 'P';
					}
				}
			}
		}
	}
}

void game_render(void){
	console_clear();

	if(game.mapId==3){
		extra_draw_cave();
	}else{
		draw_map();
	}

	draw_status();

	if(game.bagOpen==1){
		printf("背包已打开：\n");
	}else{
		printf("w/a/s/d 或方向键移动，b 背包，j 使用，k 互动，q 退出：\n");
	}

	draw_held();

	if(game.bagOpen==1){
		draw_bag();
	}
}

void game_run(void){
	while(game.running){
		int key;

		game_render();
		key = read_key();

		if(extra_handle(key)){
			continue;
		}
		if(game.bagOpen==1){
			action_handle(key);
			continue;
		}
		if(action_handle(key)){
			continue;
		}
		if(move_handle(key)){
			continue;
		}
	}
}
