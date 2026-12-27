/* mini-NES so' com CPU 6502 + MMC5 (sem video): conta ciclos por endereco e por fase do laco principal
   perfil rom.nes labels.txt quadros_de_tv [end=valor ...] -- pokes em hex aplicados depois de 60 quadros; b:tecla aperta botoes */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16;
static u8 rom[1<<20],ram[2048],wr[4][8192],ex[1024],bk[5]={0,0,0,0,0xff},exm,mul[2],nmien,mask,irqv,irqe,irqp,pad,shf; static u16 pc; static u8 A,X,Y,S,N,V,D,I,Z,C;
static int l0;
static unsigned long long cy,flat[65536]; static int dma;
static u8 rd(u16 a){ if(a<0x2000)return ram[a&2047]; if(a>=0x8000){u8 b=bk[1+((a-0x8000)>>13)]; return (b&128)?rom[(b&127)*8192+(a&8191)]:wr[b&3][a&8191];} if(a>=0x6000)return wr[bk[0]&3][a&8191];
 if(a==0x2002)return 0x80; if(a==0x4016){u8 r=shf&1; shf=shf>>1|128; return r;} if(a==0x5204){u8 r=irqp?0x80:0; irqp=0; return r|0x40;} if(a==0x5205)return mul[0]*mul[1]; if(a==0x5206)return mul[0]*mul[1]>>8; if(a>=0x5c00&&a<0x6000)return ex[a&1023]; return 0; }
static void wt(u16 a,u8 v){ if(a<0x2000)ram[a&2047]=v; else if(a>=0x8000){u8 b=bk[1+((a-0x8000)>>13)]; if(!(b&128))wr[b&3][a&8191]=v;} else if(a>=0x6000)wr[bk[0]&3][a&8191]=v; else if(a==0x2000)nmien=v>>7; else if(a==0x2001)mask=v; else if(a==0x4014)dma=513; else if(a==0x4016){ if(v&1)shf=pad; }
 else if(a>=0x5113&&a<=0x5117)bk[a-0x5113]=a==0x5117?v|128:v; else if(a==0x5203)irqv=v; else if(a==0x5204)irqe=v>>7; else if(a==0x5205)mul[0]=v; else if(a==0x5206)mul[1]=v; else if(a>=0x5c00&&a<0x6000)ex[a&1023]=v; }
#define R16(a) (rd(a)|rd((a)+1)<<8)
#define P(v) (ram[256+S--]=(v))
#define Q() (ram[256+(u8)++S])
static u8 fl(int b){return N<<7|V<<6|32|b<<4|D<<3|I<<2|Z<<1|C;} static void sf(u8 v){N=v>>7;V=v>>6&1;D=v>>3&1;I=v>>2&1;Z=v>>1&1;C=v&1;}
static void nz(u8 v){N=v>>7;Z=!v;} static void adc(u8 v){int t=A+v+C;V=(~(A^v)&(A^t)&128)>>7;C=t>255;A=t;nz(A);} static void cmp(u8 r,u8 v){C=r>=v;nz(r-v);}
static char *nm[65536]; static u16 lo[65536];
static u16 L(const char*n){for(int i=0;i<65536;i++)if(nm[i]&&!strcmp(nm[i],n))return i; for(int i=0;i<65536;i++){char*p=nm[i];if(p&&strstr(p,n)){size_t k=strlen(n);char*q=strstr(p,n);if((q==p||q[-1]=='|')&&(q[k]==0||q[k]=='|'))return i;}} fprintf(stderr,"sem rotulo %s\n",n);exit(1);}
int main(int c,char**v){ FILE*f=fopen(v[1],"rb"); fseek(f,16,0); if(fread(rom,1,1<<20,f)!=1<<20)return 1; f=fopen(v[2],"r"); unsigned a; char n[200]; while(fscanf(f,"al %x .%199s\n",&a,n)==2){ if(n[0]=='@')continue; a&=65535; if(nm[a]){char*q=malloc(strlen(nm[a])+strlen(n)+2);sprintf(q,"%s|%s",nm[a],n);nm[a]=q;} else nm[a]=strdup(n);}
 u16 ml=L("mainloop"),mle=L("rays"),fr=L("frames"),nmi=R16(0xfffa),irq=R16(0xfffe); pc=R16(0xfffc); S=255;I=1; int tv=atoi(v[3]); unsigned long long nx=29780,t2=0,ph[64]={0},pin=0,pirq=0,wait=0,ov=0; u16 pt[64];int np=0,cur=-1,in=0; int ln=-1; u8 f0=0; int nf=0,st=0; u16 ist=0;
 for(int k=0;k<tv+120;){ unsigned long long c0=cy;
  if(cy>=nx){ k++; nx+=29780+(k&1); ln=0; if(k==120){memset(flat,0,sizeof flat);memset(ph,0,sizeof ph);pin=pirq=wait=ov=0;t2=cy;nf=0;st=1;}
   if(k==60||k==119)for(int i=4;i<c;i++){ unsigned x,y; char l[80]; int o=0; if(v[i][0]=='b')pad=strtol(v[i]+2,0,16); else if(sscanf(v[i],"%79[^=+]+%d=%x",l,&o,&y)==3||(o=0,sscanf(v[i],"%79[^=]=%x",l,&y)==2))wt(L(l)+o,y); }
   if(nmien){P(pc>>8);P(pc);P(fl(0));I=1;pc=nmi;cy+=7;in|=1;} }
  if(irqe&&(mask&24)&&ln>=0){ unsigned long long t=nx-29780+2387+(unsigned long long)(irqv+l0)*341/3; if(irqv&&ln!=irqv&&cy>=t&&cy<t+300){irqp=1;ln=irqv;} }
  if(irqp&&irqe&&!I){P(pc>>8);P(pc);P(fl(0));I=1;pc=irq;cy+=7;in|=2;}
  u16 p0=pc; if(pc==ml&&!in){cur=-1;}
  if(!in&&pc>=ml&&pc<mle){ if(rd(pc)==0x20){u16 t=R16(pc+1);int i;for(i=0;i<np&&pt[i]!=t;i++);if(i==np)pt[np++]=t;cur=i;} else cur=-1; }
  u8 op=rd(pc++); u16 ea=0; int x=0; int m=op&31,cc=op&3;
#define IMM ea=pc++
#define ZP ea=rd(pc++)
#define AB (ea=R16(pc),pc+=2)
#define IX(r,b) {u16 b0=b;ea=b0+r;x=(ea^b0)>>8!=0;}
  int cyc=2; int wrt=(op>>5)==4&&(cc!=0||m!=0x10);
  /* modo de enderecamento */
  int mode=0; /*1 imm 2 zp 3 abs 4 zpx 5 absx 6 absy 7 indx 8 indy 9 zpy*/
  if(cc==1){static const u8 t[8]={7,2,1,3,8,4,6,5};mode=t[m>>2];}
  else if(cc==2&&m!=0x0a&&m!=0x1a&&m!=0x12){ if(m==2)mode=1;else if(m==6)mode=2;else if(m==0xe)mode=3;else if(m==0x16)mode=(op>>5==4||op>>5==5)?9:4;else if(m==0x1e)mode=op==0xbe?6:5; }
  else if(cc==0){ if(m==0&&op>=0xa0)mode=1;else if(m==4)mode=2;else if(m==0xc)mode=3;else if(m==0x14)mode=4;else if(m==0x1c)mode=5; }
  int rmw=cc==2&&((op>>5)<4||(op>>5)>5)&&mode;
  switch(mode){case 1:IMM;cyc=2;break;case 2:ZP;cyc=3;break;case 3:if(op!=0x4c&&op!=0x6c){AB;cyc=4;}break;case 4:ea=(u8)(rd(pc++)+X);cyc=4;break;case 9:ea=(u8)(rd(pc++)+Y);cyc=4;break;
   case 5:{u16 b=R16(pc);pc+=2;IX(X,b);cyc=4+(x||wrt||rmw);}break;case 6:{u16 b=R16(pc);pc+=2;IX(Y,b);cyc=4+(x||wrt);}break;case 7:{u8 z=rd(pc++)+X;ea=rd(z)|rd((u8)(z+1))<<8;cyc=6;}break;case 8:{u8 z=rd(pc++);u16 b=rd(z)|rd((u8)(z+1))<<8;IX(Y,b);cyc=5+(x||wrt);}break;}
  if(rmw)cyc+=2;
  if(cc==1){ switch(op>>5){case 0:nz(A|=rd(ea));break;case 1:nz(A&=rd(ea));break;case 2:nz(A^=rd(ea));break;case 3:adc(rd(ea));break;case 4:wt(ea,A);break;case 5:nz(A=rd(ea));break;case 6:cmp(A,rd(ea));break;case 7:adc(~rd(ea));} }
  else if(cc==2&&(rmw||(m==0x0a&&op<0x80))){ u8 q=rmw?rd(ea):A,o=q; switch(op>>5){case 0:C=q>>7;q<<=1;break;case 1:q=q<<1|C;C=o>>7;break;case 2:C=q&1;q>>=1;break;case 3:q=q>>1|C<<7;C=o&1;break;case 6:q--;break;case 7:q++;} nz(q); if(rmw)wt(ea,q);else A=q; }
  else if(cc==2&&mode){ if(op>>5==4)wt(ea,X);else nz(X=rd(ea)); }
  else if((op&31)==0x10){ static u8*F[4]; F[0]=&N;F[1]=&V;F[2]=&C;F[3]=&Z; signed char d=rd(pc++); if(*F[op>>6]==(op>>5&1)){u16 o=pc;pc+=d;cyc=3+((o^pc)>>8!=0);} }
  else switch(op){ case 0x8a:nz(A=X);break;case 0xaa:nz(X=A);break;case 0x98:nz(A=Y);break;case 0xa8:nz(Y=A);break;case 0x9a:S=X;break;case 0xba:nz(X=S);break;case 0xca:nz(--X);break;case 0xe8:nz(++X);break;case 0x88:nz(--Y);break;case 0xc8:nz(++Y);break;case 0xea:break;
   case 0x18:C=0;break;case 0x38:C=1;break;case 0x58:I=0;break;case 0x78:I=1;break;case 0xb8:V=0;break;case 0xd8:D=0;break;case 0xf8:D=1;break;
   case 0x48:P(A);cyc=3;break;case 0x68:nz(A=Q());cyc=4;break;case 0x08:P(fl(1));cyc=3;break;case 0x28:sf(Q());cyc=4;break;
   case 0x20:{u16 t=R16(pc);pc++;P(pc>>8);P(pc);pc=t;cyc=6;}break;case 0x60:pc=Q();pc|=Q()<<8;pc++;cyc=6;break;case 0x40:sf(Q());pc=Q();pc|=Q()<<8;cyc=6;in=(in&2)?in&~2:0;break;
   case 0x4c:pc=R16(pc);cyc=3;break;case 0x6c:{u16 t=R16(pc);pc=rd(t)|rd((t&0xff00)|((t+1)&255))<<8;cyc=5;}break;
   case 0x24:case 0x2c:{u8 q=rd(ea);N=q>>7;V=q>>6&1;Z=!(q&A);}break;case 0x84:case 0x8c:case 0x94:wt(ea,Y);break;case 0xa0:case 0xa4:case 0xac:case 0xb4:case 0xbc:nz(Y=rd(ea));break;case 0xc0:case 0xc4:case 0xcc:cmp(Y,rd(ea));break;case 0xe0:case 0xe4:case 0xec:cmp(X,rd(ea));break;
   default:fprintf(stderr,"op %02x em %04x\n",op,p0);return 1;}
  cy+=cyc+dma;dma=0; { static int on=0; int o2=(mask&24)!=0; if(o2&&!on){ long long d=(long long)(cy-(nx-29780+2387)); l0=d<0?0:(int)(d*3/341)+1; } on=o2; }  /* o MMC5 conta a partir da 1a linha desenhada */
  unsigned long long dt=cy-c0; flat[p0]+=dt; if(in&2)pirq+=dt;else if(in)pin+=dt;else if(cur>=0)ph[cur]+=dt; else ov+=dt;
  if(st&&ram[fr&2047]!=f0){nf++;} f0=ram[fr&2047];
 }
 double T=cy-t2; printf("%d quadros em %d de TV = %.2f fps; %.0f ciclos por quadro\n",nf,tv,60.0988*nf/tv,T/nf);
 printf("  %-10s %8.0f %5.1f%%\n  %-10s %8.0f %5.1f%%\n  %-10s %8.0f %5.1f%%\n","NMI envio",pin/(double)nf,100*pin/T,"IRQ",pirq/(double)nf,100*pirq/T,"espera+laco",ov/(double)nf,100*ov/T);
 for(int i=0;i<np;i++)printf("  %-10.10s %8.0f %5.1f%%\n",nm[pt[i]]?nm[pt[i]]:"?",ph[i]/(double)nf,100*ph[i]/T);
 if(getenv("FLAT")){ unsigned long long g[65536]={0}; int l=0; for(int i=0;i<65536;i++){if(nm[i])l=i;g[l]+=flat[i];} for(int j=0;j<atoi(getenv("FLAT"));j++){int b=0;for(int i=0;i<65536;i++)if(g[i]>g[b])b=i;printf("    %04x %-24.24s %7.0f %5.1f%%\n",b,nm[b]?nm[b]:"-",g[b]/(double)nf,100*g[b]/T);g[b]=0;} }
 return 0; }
