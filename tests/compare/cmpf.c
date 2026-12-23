#include <stdio.h>
#include <stdlib.h>
int main(int c,char**v){int w=atoi(v[3]),h=atoi(v[4]),n=0,m=0,mx=0,x0=1e9,y0=1e9,x1=-1,y1=-1;size_t z=(size_t)w*h*4;unsigned char*a=malloc(z),*b=malloc(z);
if(fread(a,1,z,fopen(v[1],"rb"))!=z||fread(b,1,z,fopen(v[2],"rb"))!=z)return 1;
for(int y=0;y<h;y++)for(int x=0;x<w;x++){int d=0;for(int k=0;k<3;k++){int e=abs(a[(y*w+x)*4+k]-b[(y*w+x)*4+k]);if(e>d)d=e;}if(d>8)n++;if(d>mx)mx=d;if(d>40){m++;if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;}}
printf(">8: %d  >40: %d  max %d",n,m,mx);if(m)printf("  box x%d-%d y%d-%d",x0,x1,y0,y1);puts("");}
