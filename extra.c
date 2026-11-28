#include "game.h"

#include <stdio.h>
#include <stdlib.h>
#include <conio.h>
#include <string.h>
#include <time.h>

#define CAVE_ROWS 101
#define CAVE_COLS 101
#define ROOM_MAX 10
#define GHOST_COUNT 4

typedef struct {
	int r1;
	int c1;
	int r2;
	int c2;
} Room;

static char cave[CAVE_ROWS][CAVE_COLS + 1];
static int ghostRow[GHOST_COUNT];
static int ghostCol[GHOST_COUNT];
static int ghostStartRow[GHOST_COUNT];
static int ghostStartCol[GHOST_COUNT];
static int oreCount;
static int caveReady = 0;
static int camRow = -1;
static int camCol = -1;

static int rooms_overlap(Room a, Room b){
	return !(a.r2 + 2<b.r1||b.r2 + 2<a.r1||
			 a.c2 + 2<b.c1||b.c2 + 2<a.c1);
}

static void carve_room(Room room){
	int r;
	int c;

	for(r=room.r1;r<=room.r2;r++){
		for(c=room.c1;c<=room.c2;c++){
			cave[r][c] = '.';
		}
	}
}

static void carve_h(int r, int c1, int c2){
	int c;
	int dr;
	int t;

	if(c1>c2){
		t = c1;
		c1 = c2;
		c2 = t;
	}

	for(c=c1;c<=c2;c++){
		for(dr=-1;dr<=1;dr++){
			int rr = r + dr;
			if(rr>0&&rr<CAVE_ROWS - 1&&
				c>0&&c<CAVE_COLS - 1){
				cave[rr][c] = '.';
			}
		}
	}
}

static void carve_v(int c, int r1, int r2){
	int r;
	int dc;
	int t;

	if(r1>r2){
		t = r1;
		r1 = r2;
		r2 = t;
	}

	for(r=r1;r<=r2;r++){
		for(dc=-1;dc<=1;dc++){
			int cc = c + dc;
			if(r>0&&r<CAVE_ROWS - 1&&
				cc>0&&cc<CAVE_COLS - 1){
				cave[r][cc] = '.';
			}
		}
	}
}

static void connect_rooms(Room a, Room b){
	int ar = (a.r1 + a.r2) / 2;
	int ac = (a.c1 + a.c2) / 2;
	int br = (b.r1 + b.r2) / 2;
	int bc = (b.c1 + b.c2) / 2;

	carve_h(ar, ac, bc);
	carve_v(bc, ar, br);
}

static void cave_generate(void){
	Room rooms[ROOM_MAX];
	int roomCount = 0;
	int r;
	int c;
	int i;
	int attempt;
	int gi;

	for(r=0;r<CAVE_ROWS;r++){
		for(c=0;c<CAVE_COLS;c++){
			cave[r][c] = '#';
		}
		cave[r][CAVE_COLS] = '\0';
	}

	rooms[0].r1 = 88;
	rooms[0].c1 = 44;
	rooms[0].r2 = 99;
	rooms[0].c2 = 56;
	roomCount = 1;

	for(i=1;i<ROOM_MAX;i++){
		for(attempt=0;attempt<120;attempt++){
			Room t;
			int h = 6 + rand() % 6;
			int w = 8 + rand() % 7;
			int overlap = 0;
			int j;

			t.r1 = 2 + rand() % (CAVE_ROWS - 4 - h);
			t.c1 = 2 + rand() % (CAVE_COLS - 4 - w);
			t.r2 = t.r1 + h - 1;
			t.c2 = t.c1 + w - 1;

			for(j=0;j<roomCount;j++){
				if(rooms_overlap(t, rooms[j])){
					overlap = 1;
					break;
				}
			}
			if(overlap){
				continue;
			}

			rooms[roomCount] = t;
			roomCount++;
			break;
		}
	}

	for(i=0;i<roomCount;i++){
		carve_room(rooms[i]);
	}

	for(i=1;i<roomCount;i++){
		connect_rooms(rooms[i - 1], rooms[i]);
	}
	for(i=2;i<roomCount;i++){
		if(rand() % 2==0){
			connect_rooms(rooms[i], rooms[rand() % i]);
		}
	}

	cave[99][49] = 'H';

	{
		int cand[ROOM_MAX];
		int candCount = 0;
		int used[ROOM_MAX];
		int pick;
		int tries;
		int k;

		for(i=1;i<roomCount;i++){
			int cr = (rooms[i].r1 + rooms[i].r2) / 2;
			int cc = (rooms[i].c1 + rooms[i].c2) / 2;

			if(abs(cr - 97) + abs(cc - 49)>=12){
				cand[candCount] = i;
				candCount++;
			}
		}
		if(candCount==0){
			cand[0] = roomCount>1 ? 1 : 0;
			candCount = 1;
		}

		for(i=0;i<ROOM_MAX;i++){
			used[i] = 0;
		}

		for(gi=0;gi<GHOST_COUNT;gi++){
			pick = -1;
			for(tries=0;tries<60;tries++){
				k = rand() % candCount;
				if(used[k]==0){
					used[k] = 1;
					pick = cand[k];
					break;
				}
			}
			if(pick<0){
				pick = cand[gi % candCount];
			}

			ghostRow[gi] = (rooms[pick].r1 + rooms[pick].r2) / 2;
			ghostCol[gi] = (rooms[pick].c1 + rooms[pick].c2) / 2;
			ghostStartRow[gi] = ghostRow[gi];
			ghostStartCol[gi] = ghostCol[gi];
		}
	}

	for(i=0;i<120;i++){
		r = rand() % (CAVE_ROWS - 2) + 1;
		c = rand() % (CAVE_COLS - 2) + 1;

		if(cave[r][c]!='.'){
			continue;
		}
		if(abs(r - 97) + abs(c - 49)<8){
			continue;
		}
		for(gi=0;gi<GHOST_COUNT;gi++){
			if(abs(r - ghostRow[gi]) + abs(c - ghostCol[gi])<4){
				break;
			}
		}
		if(gi<GHOST_COUNT){
			continue;
		}

		if(i % 2==0){
			cave[r][c] = 'O';
		}else{
			cave[r][c] = 'R';
		}
	}

	oreCount = 0;
	caveReady = 1;
}

void extra_init(void){
	srand((unsigned)time(NULL));
	cave_generate();
}

void extra_enter_cave(void){
	game.mapId = 3;
	game.row = 97;
	game.col = 49;
	camRow = -1;
	camCol = -1;
}

void extra_leave_cave(void){
	game.mapId = 0;
	game.row = 5;
	game.col = 11;
	camRow = -1;
	camCol = -1;
}

static int cave_walkable(int r, int c){
	if(r<=0||r>=CAVE_ROWS - 1||
		c<=0||c>=CAVE_COLS - 1){
		return 0;
	}
	return cave[r][c]=='.'||cave[r][c]=='H';
}

static void cave_respawn(void){
	int i;

	game.row = 97;
	game.col = 49;
	for(i=0;i<GHOST_COUNT;i++){
		ghostRow[i] = ghostStartRow[i];
		ghostCol[i] = ghostStartCol[i];
	}
	camRow = -1;
	camCol = -1;

	if(game.energy>5){
		game.energy = game.energy - 5;
	}else{
		game.energy = 0;
	}

	printf("\a你被鬼抓住了！回到洞口，体力 -5。\n");
	printf("按任意键继续...");
	_getch();
}

static int ghost_step(int g){
	int dirs[4][2] = { { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } };
	int choice = -1;
	int i;

	if(rand() % 100<20){
		int best = 100000;

		for(i=0;i<4;i++){
			int nr = ghostRow[g] + dirs[i][0];
			int nc = ghostCol[g] + dirs[i][1];

			if(cave_walkable(nr, nc)){
				int dist = abs(nr - game.row) + abs(nc - game.col);
				if(dist<best){
					best = dist;
					choice = i;
				}
			}
		}
	}

	if(choice<0){
		int start = rand() % 4;

		for(i=0;i<4;i++){
			int d = (start + i) % 4;
			int nr = ghostRow[g] + dirs[d][0];
			int nc = ghostCol[g] + dirs[d][1];

			if(cave_walkable(nr, nc)){
				choice = d;
				break;
			}
		}
	}

	if(choice>=0){
		ghostRow[g] = ghostRow[g] + dirs[choice][0];
		ghostCol[g] = ghostCol[g] + dirs[choice][1];
	}

	return ghostRow[g]==game.row&&ghostCol[g]==game.col;
}

static int ghost_turn(void){
	int g;
	int i;

	for(g=0;g<GHOST_COUNT;g++){
		for(i=0;i<2;i++){
			if(ghost_step(g)){
				cave_respawn();
				return 1;
			}
		}
	}
	return 0;
}

static void camera_update(void){
	camRow = game.row - MAP_ROWS / 2;
	camCol = game.col - MAP_COLS / 2;

	if(camRow<0){
		camRow = 0;
	}
	if(camRow>CAVE_ROWS - MAP_ROWS){
		camRow = CAVE_ROWS - MAP_ROWS;
	}
	if(camCol<0){
		camCol = 0;
	}
	if(camCol>CAVE_COLS - MAP_COLS){
		camCol = CAVE_COLS - MAP_COLS;
	}
}

void extra_draw_cave(void){
	int viewRow;
	int viewCol;
	int r;
	int c;
	int g;
	int ghost;

	camera_update();
	viewRow = camRow;
	viewCol = camCol;

	for(r=0;r<MAP_ROWS;r++){
		for(c=0;c<MAP_COLS;c++){
			int wr = viewRow + r;
			int wc = viewCol + c;
			int dr = wr - game.row;
			int dc = wc - game.col;
			int dist = dr * dr + dc * dc;
			char tile;

			if(dist>18){
				tile = ' ';
			}else{
				tile = cave[wr][wc];
			}

			ghost = 0;
			for(g=0;g<GHOST_COUNT;g++){
				if(wr==ghostRow[g]&&wc==ghostCol[g]&&dist<=18){
					ghost = 1;
				}
			}

			if(wr==game.row&&wc==game.col){
				printf("@");
			}else if(ghost){
				printf("G");
			}else{
				printf("%c", tile);
			}
		}
		printf("\n");
	}
}

void extra_move_cave(int dr, int dc){
	int nr = game.row + dr;
	int nc = game.col + dc;
	char tile;
	int g;

	if(nr<0||nr>=CAVE_ROWS||nc<0||nc>=CAVE_COLS){
		return;
	}

	tile = cave[nr][nc];

	if(tile=='H'){
		extra_leave_cave();
		return;
	}

	if(tile=='#'||tile=='O'||tile=='R'){
		return;
	}

	for(g=0;g<GHOST_COUNT;g++){
		if(nr==ghostRow[g]&&nc==ghostCol[g]){
			cave_respawn();
			return;
		}
	}

	game.row = nr;
	game.col = nc;

	ghost_turn();
}

void extra_action_cave(void){
	int dirs[4][2] = { { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } };
	int i;

	if(game.energy<2||game.held!=pickaxe){
		return;
	}

	for(i=0;i<4;i++){
		int r = game.row + dirs[i][0];
		int c = game.col + dirs[i][1];

		if(r<=0||r>=CAVE_ROWS - 1||
			c<=0||c>=CAVE_COLS - 1){
			continue;
		}

		if(cave[r][c]=='O'){
			cave[r][c] = '.';
			oreCount = oreCount + 1;
			game.energy = game.energy - 2;
			return;
		}

		if(cave[r][c]=='R'){
			cave[r][c] = '.';
			game.stone = game.stone + 2;
			game.energy = game.energy - 2;
			return;
		}
	}
}

int extra_ore_count(void){
	return oreCount;
}

void extra_sell_ore(void){
	oreCount = oreCount - 1;
}

static void extra_save(FILE *fp){
	int r;
	int g;

	fprintf(fp, "cave2 %d %d %d\n", caveReady, oreCount, GHOST_COUNT);
	for(g=0;g<GHOST_COUNT;g++){
		fprintf(fp, "%d %d ", ghostRow[g], ghostCol[g]);
	}
	fprintf(fp, "\n");

	for(r=0;r<CAVE_ROWS;r++){
		fprintf(fp, "%s\n", cave[r]);
	}
}

static void extra_load(FILE *fp){
	char tag[16] = "";
	int ready = 0;
	int ore = 0;
	int count = 0;
	int g;
	int r;

	fscanf(fp, "%15s %d %d %d", tag, &ready, &ore, &count);
	if(strcmp(tag, "cave2")!=0){
		return;
	}
	if(count>GHOST_COUNT){
		count = GHOST_COUNT;
	}

	caveReady = ready;
	oreCount = ore;

	for(g=0;g<count;g++){
		fscanf(fp, "%d %d", &ghostRow[g], &ghostCol[g]);
		ghostStartRow[g] = ghostRow[g];
		ghostStartCol[g] = ghostCol[g];
	}

	for(r=0;r<CAVE_ROWS;r++){
		fscanf(fp, "%101s", cave[r]);
	}

	camRow = -1;
	camCol = -1;
}

static void save_game(int slot){
	char filename[32];
	FILE *fp;
	int r;
	int c;
	int heldValue;

	sprintf(filename, "save%d.txt", slot);
	fp = fopen(filename, "w");
	if(fp==NULL){
		printf("存档失败，无法打开 %s\n", filename);
		return;
	}

	heldValue = (int)game.held;
	fprintf(fp, "%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n",
			game.day, game.energy, game.coins,
			game.seed, game.pumpkinSeed,
			game.radish, game.pumpkin,
			game.wood, game.stone,
			game.forestUnlocked, game.task2Done,
			game.mapId, game.row, game.col, heldValue);

	for(r=0;r<MAP_ROWS;r++){
		fprintf(fp, "%s\n", farm[r]);
	}
	for(r=0;r<MAP_ROWS;r++){
		fprintf(fp, "%s\n", forest[r]);
	}
	for(r=0;r<MAP_ROWS;r++){
		for(c=0;c<MAP_COLS;c++){
			fprintf(fp, "%d ", growTimer[r][c]);
		}
	}
	fprintf(fp, "\n");
	extra_save(fp);

	fclose(fp);
	printf("已存档到 %s\n", filename);
}

static void load_game(int slot){
	char filename[32];
	FILE *fp;
	int r;
	int c;
	int heldValue = 0;

	sprintf(filename, "save%d.txt", slot);
	fp = fopen(filename, "r");
	if(fp==NULL){
		printf("这个档没有存档：%s\n", filename);
		return;
	}

	fscanf(fp, "%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
		   &game.day, &game.energy, &game.coins,
		   &game.seed, &game.pumpkinSeed,
		   &game.radish, &game.pumpkin,
		   &game.wood, &game.stone,
		   &game.forestUnlocked, &game.task2Done,
		   &game.mapId, &game.row, &game.col, &heldValue);

	game.held = (enum tool)heldValue;

	for(r=0;r<MAP_ROWS;r++){
		fscanf(fp, "%16s", farm[r]);
	}
	for(r=0;r<MAP_ROWS;r++){
		fscanf(fp, "%16s", forest[r]);
	}
	for(r=0;r<MAP_ROWS;r++){
		for(c=0;c<MAP_COLS;c++){
			fscanf(fp, "%d", &growTimer[r][c]);
		}
	}

	extra_load(fp);

	fclose(fp);
	printf("读档成功：第 %d 天\n", game.day);
}

int extra_handle(int key){
	int ch;

	if(key==KEY_F5){
		printf("\n存档到哪个档？1/2/3，q 取消：");
		ch = _getch();

		if(ch>='1'&&ch<='3'){
			save_game(ch - '0');
			printf("按任意键继续...");
			_getch();
		}
		return 1;
	}

	if(key==KEY_F9){
		printf("\n读取哪个档？1/2/3，q 取消：");
		ch = _getch();

		if(ch>='1'&&ch<='3'){
			load_game(ch - '0');
			printf("按任意键继续...");
			_getch();
		}
		return 1;
	}

	return 0;
}
