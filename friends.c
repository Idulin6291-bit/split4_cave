#include <stdio.h>

#define MAXN 105

int n;
int dp[MAXN][MAXN];
int mark[MAXN];

/* 从 i 出发，把与 i 直接/间接相连的所有人打上同一个编号 count */
void dfs(int i, int count) {
	mark[i] = count;                 /* 起点自己也要标记！ */
	for (int j = 1; j <= n; j++) {
		if (dp[i][j] == 1 && mark[j] == 0) {
			dfs(j, count);
		}
	}
}

int main(void) {
	if (scanf("%d", &n) != 1) return 0;

	for (int i = 1; i <= n; i++) {
		for (int j = 1; j <= n; j++) {
			scanf("%d", &dp[i][j]);
		}
	}

	for (int i = 1; i <= n; i++) mark[i] = 0;

	int count = 0;
	for (int i = 1; i <= n; i++) {
		if (mark[i] == 0) {          /* 发现一个新朋友圈 */
			count++;
			dfs(i, count);
		}
	}

	printf("%d\n", count);
	return 0;
}
