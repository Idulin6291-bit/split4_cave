#include "game.h"

#include <stdio.h>
#include <conio.h>

static void try_move(int dr, int dc){
	int nr = game.row + dr;
	int nc = game.col + dc;
	char tile;

	if(game.mapId==3){
		extra_move_cave(dr, dc);
		return;
	}

	if(nr<0||nr>=MAP_ROWS||nc<0||nc>=MAP_COLS){
		return;
	}

	if(game.mapId==0){
		tile = house[nr][nc];
	}else if(game.mapId==1){
		tile = farm[nr][nc];
	}else{
		tile = forest[nr][nc];
	}

	if(tile=='D'){
		extra_enter_cave();
		return;
	}

	if(tile=='F'){
		if(game.mapId==0){
			game.mapId = 1;
			game.row = 8;
			game.col = 7;
		}else if(game.mapId==2){
			game.mapId = 1;
			game.row = 8;
			game.col = 10;
		}
		return;
	}

	if(tile=='H'){
		game.mapId = 0;
		game.row = 8;
		game.col = 7;
		return;
	}

	if(tile=='W'){
		if(game.forestUnlocked==1){
			game.mapId = 2;
			game.row = 8;
			game.col = 7;
		}else{
			printf("森林还没解锁，先去任务牌\n");
			printf("按任意键继续...");
			_getch();
		}
		return;
	}

	if(tile=='#'||tile=='T'||tile=='R'){
		return;
	}

	game.row = nr;
	game.col = nc;
}

int move_handle(int key){
	if(key=='w'||key==KEY_UP){
		try_move(-1, 0);
		return 1;
	}
	if(key=='s'||key==KEY_DOWN){
		try_move(1, 0);
		return 1;
	}
	if(key=='a'||key==KEY_LEFT){
		try_move(0, -1);
		return 1;
	}
	if(key=='d'||key==KEY_RIGHT){
		try_move(0, 1);
		return 1;
	}
	if(key=='q'){
		game.running = 0;
		return 1;
	}
	return 0;
}
