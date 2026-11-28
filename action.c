#include "game.h"

#include <stdio.h>
#include <stdlib.h>
#include <conio.h>

static void task_board(void);
static void shop(void);

static void set_held(int key){
	if(key=='1'){
		game.held = hoe;
	}else if(key=='2'){
		game.held = axe;
	}else if(key=='3'){
		game.held = pickaxe;
	}else if(key=='4'){
		game.held = radish_seed;
	}else if(key=='5'){
		game.held = pumpkin_seed;
	}
}

static void bag_key(int key){
	if(key=='b'){
		game.bagOpen = 0;
		return;
	}

	if(key==KEY_UP){
		if(game.held==hoe){
			game.held = pumpkin_seed;
		}else if(game.held==axe){
			game.held = hoe;
		}else if(game.held==pickaxe){
			game.held = axe;
		}else if(game.held==radish_seed){
			game.held = pickaxe;
		}else{
			game.held = radish_seed;
		}
		return;
	}

	if(key==KEY_DOWN){
		if(game.held==hoe){
			game.held = axe;
		}else if(game.held==axe){
			game.held = pickaxe;
		}else if(game.held==pickaxe){
			game.held = radish_seed;
		}else if(game.held==radish_seed){
			game.held = pumpkin_seed;
		}else{
			game.held = hoe;
		}
		return;
	}

	if(key>='1'&&key<='5'){
		set_held(key);
		return;
	}

	if(key=='e'&&game.radish>0&&game.energy<game.maxEnergy){
		game.radish = game.radish - 1;
		game.energy = game.energy + 10;
		if(game.energy>game.maxEnergy){
			game.energy = game.maxEnergy;
		}
		return;
	}

	if(key=='r'&&game.pumpkin>0&&game.energy<game.maxEnergy){
		game.pumpkin = game.pumpkin - 1;
		game.energy = game.energy + 8;
		if(game.energy>game.maxEnergy){
			game.energy = game.maxEnergy;
		}
	}
}

static void use_tool(void){
	if(game.held==hoe&&game.mapId==1&&game.energy>=2){
		if(game.row>0&&farm[game.row - 1][game.col]=='x'){
			farm[game.row - 1][game.col] = '~';
			game.energy = game.energy - 2;
		}else if(game.row<9&&farm[game.row + 1][game.col]=='x'){
			farm[game.row + 1][game.col] = '~';
			game.energy = game.energy - 2;
		}else if(game.col>0&&farm[game.row][game.col - 1]=='x'){
			farm[game.row][game.col - 1] = '~';
			game.energy = game.energy - 2;
		}else if(game.col<15&&farm[game.row][game.col + 1]=='x'){
			farm[game.row][game.col + 1] = '~';
			game.energy = game.energy - 2;
		}
		return;
	}

	if(game.mapId==1&&
		((game.held==radish_seed&&game.seed>0)||
		 (game.held==pumpkin_seed&&game.pumpkinSeed>0))){
		char cropChar;

		if(game.held==radish_seed){
			cropChar = 'g';
		}else{
			cropChar = 'p';
		}

		if(game.row>0&&farm[game.row - 1][game.col]=='~'){
			farm[game.row - 1][game.col] = cropChar;
			growTimer[game.row - 1][game.col] = 2;
			if(game.held==radish_seed){
				game.seed = game.seed - 1;
			}else{
				game.pumpkinSeed = game.pumpkinSeed - 1;
			}
		}else if(game.row<9&&farm[game.row + 1][game.col]=='~'){
			farm[game.row + 1][game.col] = cropChar;
			growTimer[game.row + 1][game.col] = 2;
			if(game.held==radish_seed){
				game.seed = game.seed - 1;
			}else{
				game.pumpkinSeed = game.pumpkinSeed - 1;
			}
		}else if(game.col>0&&farm[game.row][game.col - 1]=='~'){
			farm[game.row][game.col - 1] = cropChar;
			growTimer[game.row][game.col - 1] = 2;
			if(game.held==radish_seed){
				game.seed = game.seed - 1;
			}else{
				game.pumpkinSeed = game.pumpkinSeed - 1;
			}
		}else if(game.col<15&&farm[game.row][game.col + 1]=='~'){
			farm[game.row][game.col + 1] = cropChar;
			growTimer[game.row][game.col + 1] = 2;
			if(game.held==radish_seed){
				game.seed = game.seed - 1;
			}else{
				game.pumpkinSeed = game.pumpkinSeed - 1;
			}
		}
		return;
	}

	if(game.mapId==2&&game.energy>=2&&
		(game.held==axe||game.held==pickaxe)){
		char want;

		if(game.held==axe){
			want = 'T';
		}else{
			want = 'R';
		}

		if(game.row>0&&forest[game.row - 1][game.col]==want){
			if(want=='T'){
				game.wood = game.wood + 2;
			}else{
				game.stone = game.stone + 2;
			}
			forest[game.row - 1][game.col] = '.';
			game.energy = game.energy - 2;
		}else if(game.row<9&&forest[game.row + 1][game.col]==want){
			if(want=='T'){
				game.wood = game.wood + 2;
			}else{
				game.stone = game.stone + 2;
			}
			forest[game.row + 1][game.col] = '.';
			game.energy = game.energy - 2;
		}else if(game.col>0&&forest[game.row][game.col - 1]==want){
			if(want=='T'){
				game.wood = game.wood + 2;
			}else{
				game.stone = game.stone + 2;
			}
			forest[game.row][game.col - 1] = '.';
			game.energy = game.energy - 2;
		}else if(game.col<15&&forest[game.row][game.col + 1]==want){
			if(want=='T'){
				game.wood = game.wood + 2;
			}else{
				game.stone = game.stone + 2;
			}
			forest[game.row][game.col + 1] = '.';
			game.energy = game.energy - 2;
		}
	}
}

static void interact(void){
	int nearBed = 0;
	int nearShop = 0;
	int nearBoard = 0;

	if(game.mapId==0&&
		game.row>0&&game.row<9&&
		game.col>0&&game.col<15){
		if(house[game.row - 1][game.col]=='B') nearBed = 1;
		if(house[game.row + 1][game.col]=='B') nearBed = 1;
		if(house[game.row][game.col - 1]=='B') nearBed = 1;
		if(house[game.row][game.col + 1]=='B') nearBed = 1;

		if(house[game.row - 1][game.col]=='S') nearShop = 1;
		if(house[game.row + 1][game.col]=='S') nearShop = 1;
		if(house[game.row][game.col - 1]=='S') nearShop = 1;
		if(house[game.row][game.col + 1]=='S') nearShop = 1;

		if(house[game.row - 1][game.col]=='U') nearBoard = 1;
		if(house[game.row + 1][game.col]=='U') nearBoard = 1;
		if(house[game.row][game.col - 1]=='U') nearBoard = 1;
		if(house[game.row][game.col + 1]=='U') nearBoard = 1;
	}

	if(nearBed==1){
		game_next_day();
		return;
	}

	if(nearBoard==1){
		task_board();
		return;
	}

	if(nearShop==1){
		shop();
		return;
	}

	if(game.mapId==1){
		if(game.row>0&&
			(farm[game.row - 1][game.col]=='G'||
			 farm[game.row - 1][game.col]=='P')){
			if(farm[game.row - 1][game.col]=='G'){
				game.radish = game.radish + 1;
			}else{
				game.pumpkin = game.pumpkin + 1;
			}
			farm[game.row - 1][game.col] = '~';
		}else if(game.row<9&&
				   (farm[game.row + 1][game.col]=='G'||
					farm[game.row + 1][game.col]=='P')){
			if(farm[game.row + 1][game.col]=='G'){
				game.radish = game.radish + 1;
			}else{
				game.pumpkin = game.pumpkin + 1;
			}
			farm[game.row + 1][game.col] = '~';
		}else if(game.col>0&&
				   (farm[game.row][game.col - 1]=='G'||
					farm[game.row][game.col - 1]=='P')){
			if(farm[game.row][game.col - 1]=='G'){
				game.radish = game.radish + 1;
			}else{
				game.pumpkin = game.pumpkin + 1;
			}
			farm[game.row][game.col - 1] = '~';
		}else if(game.col<15&&
				   (farm[game.row][game.col + 1]=='G'||
					farm[game.row][game.col + 1]=='P')){
			if(farm[game.row][game.col + 1]=='G'){
				game.radish = game.radish + 1;
			}else{
				game.pumpkin = game.pumpkin + 1;
			}
			farm[game.row][game.col + 1] = '~';
		}
	}
}

static void task_board(void){
	int ch;

	while(1){
		console_clear();

		printf("===== 任务牌 =====\n");

		printf("1 积蓄 150 金币：");
		if(game.forestUnlocked==1){
			printf("已完成\n");
		}else{
			printf("未完成（当前 %d/150）\n", game.coins);
		}

		printf("2 交付 5 木材 + 3 石块：");
		if(game.task2Done==1){
			printf("已完成\n");
		}else{
			printf("未完成（木材 %d/5，石块 %d/3）\n",
				   game.wood, game.stone);
		}

		printf("按 1/2 提交，按 q 离开\n");
		ch = _getch();

		if(ch=='1'){
			if(game.forestUnlocked==0&&game.coins>=150){
				game.forestUnlocked = 1;
			}
		}else if(ch=='2'){
			if(game.task2Done==0&&
				game.wood>=5&&game.stone>=3){
				game.wood = game.wood - 5;
				game.stone = game.stone - 3;
				game.coins = game.coins + 100;
				game.task2Done = 1;
			}
		}else if(ch=='q'){
			break;
		}
	}
}

static void shop(void){
	int ch;

	while(1){
		console_clear();

		printf("===== 商店 =====\n");
		printf("金币 %d   萝卜 %d   南瓜 %d\n",
			   game.coins, game.radish, game.pumpkin);
		printf("萝卜种子 %d   南瓜种子 %d\n",
			   game.seed, game.pumpkinSeed);
		printf("1 卖一个萝卜（+20 金币）\n");
		printf("2 买一个萝卜种子（-8 金币）\n");
		printf("3 卖一个木材（+5 金币）\n");
		printf("4 卖一个石块（+2 金币）\n");
		printf("5 买一个南瓜种子（-20 金币）\n");
		printf("6 卖一个南瓜（+55 金币）\n");
		printf("7 卖一个矿石（+6 金币）\n");
		printf("8 离开\n");

		ch = _getch();

		if(ch=='1'&&game.radish>0){
			game.radish = game.radish - 1;
			game.coins = game.coins + 20;
		}else if(ch=='2'&&game.coins>=8){
			game.coins = game.coins - 8;
			game.seed = game.seed + 1;
		}else if(ch=='3'&&game.wood>0){
			game.wood = game.wood - 1;
			game.coins = game.coins + 5;
		}else if(ch=='4'&&game.stone>0){
			game.stone = game.stone - 1;
			game.coins = game.coins + 2;
		}else if(ch=='5'&&game.coins>=20){
			game.coins = game.coins - 20;
			game.pumpkinSeed = game.pumpkinSeed + 1;
		}else if(ch=='6'&&game.pumpkin>0){
			game.pumpkin = game.pumpkin - 1;
			game.coins = game.coins + 55;
		}else if(ch=='7'&&extra_ore_count()>0){
			extra_sell_ore();
			game.coins = game.coins + 6;
		}else if(ch=='8'||ch=='q'){
			break;
		}
	}
}

int action_handle(int key){
	if(game.bagOpen==1){
		bag_key(key);
		return 1;
	}

	if(key=='b'){
		game.bagOpen = 1;
		return 1;
	}

	if(key>='1'&&key<='5'){
		set_held(key);
		return 1;
	}

	if(key=='j'){
		if(game.mapId==3){
			extra_action_cave();
		}else{
			use_tool();
		}
		return 1;
	}

	if(key=='k'){
		interact();
		return 1;
	}

	return 0;
}
