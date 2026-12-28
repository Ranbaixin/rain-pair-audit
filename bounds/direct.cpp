// Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
// SPDX-License-Identifier: Apache-2.0
// Directly score all 15 partitions of every block. Input is a local pipe.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <vector>
#ifdef NDEBUG
#error Active assertions required
#endif
using namespace std;
using Edge = array<int,2>;
struct Score {
    long long rank=0, loss=0;
    Score operator+(Score r) const {return {rank+r.rank,loss+r.loss};}
};

int n, dates, y[33][48], label[33][33];
long double p[33][33][48];
Score same[528], across[528][528];
vector<Edge> pairs, edges;
vector<array<int,3>> mat;
vector<array<int,5>> designs;

void resolutions(int mask, int start, int depth, array<int,5> seq) {
    if (depth==5) {
        assert(mask==32767);
        designs.push_back(seq);
        return;
    }
    for (int k=start;k<15;++k) {
        auto [x,y,z]=mat[k];
        int h=(1<<x)|(1<<y)|(1<<z);
        if (!(h&mask)) {
            seq[depth]=k;
            resolutions(mask|h,k+1,depth+1,seq);
        }
    }
}

Score compare(int i,int j,int u,int v) {
    Score s;
    for (int t=0;t<dates;++t) {
        int d=y[i][t]-y[u][t];
        if (d==0) continue;
        auto delta=p[i][j][t]-p[u][v][t];
        int sign=(delta>1e-9L)-(delta< -1e-9L);
        s.rank+=1+sign*((d>0)-(d<0));
        s.loss+=abs(d)-d*sign;
    }
    return s;
}

void prepare() {
    cin>>n>>dates;
    assert((n==33 && dates==48) || (n==32 && dates==12));
    for (int i=0;i<n;++i) {
        for (int t=0;t<dates;++t) cin>>y[i][t];
        for (int j=0;j<n;++j) if (i!=j)
            for (int t=0;t<dates;++t) cin>>p[i][j][t];
    }
    assert(cin);
    for (int i=0;i<n;++i) for (int j=i+1;j<n;++j) {
        if (j<6) pairs.push_back({i,j});
        int k=int(edges.size());
        edges.push_back({i,j});
        label[i][j]=label[j][i]=k;
        same[k]=compare(i,j,j,i);
        for (int h=0;h<k;++h) {
            auto [u,v]=edges[h];
            if (u==i || u==j || v==i || v==j) continue;
            across[h][k]=across[k][h]=compare(i,j,u,v)+compare(i,j,v,u)
                +compare(j,i,u,v)+compare(j,i,v,u);
        }
    }
    for (int i=0;i<15;++i) for (int j=i+1;j<15;++j) for (int k=j+1;k<15;++k) {
        int bits=0;
        for (int a:{i,j,k}) for (int b:pairs[a]) bits|=1<<b;
        if (bits==63) mat.push_back({i,j,k});
    }
    resolutions(0,0,0,{});
    assert(mat.size()==15 && designs.size()==6);
}

struct Total {
    long long low=0,mid=0,high=0,five_low=0,five_high=0;
    long long changes=0,more_low=0,more_high=0;
    void add(long long sum,long long u,long long v) {
        auto x=min(6*u,3*(sum-v)),z=max(6*v,3*(sum-u));
        low+=x; mid+=2*sum; high+=z; five_low+=6*u; five_high+=6*v;
        changes+=x!=z; more_low+=x<6*u; more_high+=z>6*v;
    }
    void print() const {
        cout<<low<<' '<<mid<<' '<<high<<' '<<five_low<<' '<<five_high<<' '
            <<changes<<' '<<more_low<<' '<<more_high<<"\n";
    }
};
Total order,loss;
long long count_blocks=0;
void scan(const array<int,6>& s) {
    ++count_blocks;
    int h[15];
    for (int k=0;k<15;++k) {
        auto [i,j]=pairs[k];
        h[k]=label[s[i]][s[j]];
    }
    Score r[15],sum;
    for (int k=0;k<15;++k) {
        auto [i,j,l]=mat[k];
        int a=h[i], b=h[j], c=h[l];
        r[k]=same[a]+same[b]+same[c]+across[a][b]+across[a][c]+across[b][c];
        sum=sum+r[k];
    }
    Score lo=sum,hi;
    for (auto f:designs) {
        Score z;
        for (int k:f) z=z+r[k];
        lo.rank=min(lo.rank,z.rank); hi.rank=max(hi.rank,z.rank);
        lo.loss=min(lo.loss,z.loss); hi.loss=max(hi.loss,z.loss);
    }
    order.add(sum.rank,lo.rank,hi.rank);
    loss.add(sum.loss,lo.loss,hi.loss);
}
void all(int start,int depth,array<int,6> s) {
    if (depth==6) {scan(s); return;}
    for (int i=start;i<=n-6+depth;++i) {
        s[depth]=i;
        all(i+1,depth+1,s);
    }
}
int main() {
    prepare();
    all(0,0,{});
    cout<<count_blocks<<"\n";
    order.print();
    loss.print();
}
