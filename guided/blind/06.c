#include <stdbool.h>
#include <stdint.h>
struct reading { uint64_t time; uint32_t payload; };
enum fetch { OK, END, ERROR };
enum status { MERGED, INPUT_ERROR, SINK_ERROR, ORDER_ERROR };
enum fetch next(unsigned source, struct reading *out);
bool emit(struct reading value, unsigned source);
struct workspace;
enum status merge(unsigned sources, struct workspace *work);
/* --- */
struct entry { uint64_t time; uint32_t payload, source; };
struct workspace { struct entry head[512]; };
static bool earlier(struct entry a, struct entry b) {
    return a.time < b.time || (a.time == b.time && a.source < b.source);
}
static void repair(struct entry *a, int n, int i) {
    while (2*i+1 < n) {
        int first=2*i+1;
        if (first+1<n && earlier(a[first+1],a[first])) ++first;
        if (!earlier(a[first],a[i])) break;
        struct entry tmp=a[i]; a[i]=a[first]; a[first]=tmp;
        i=first;
    }
}
enum status merge(unsigned sources, struct workspace *work) {
    struct entry *a=work->head;
    int n=0;
    struct reading r;
    for (unsigned i=0; i<sources; ++i) {
        enum fetch response=next(i,&r);
        if (response==ERROR) return INPUT_ERROR;
        if (response==OK) a[n++]=(struct entry){r.time,r.payload,i};
    }
    for (int i=n/2; i>0; --i) repair(a,n,i-1);
    while (n) {
        struct entry old=a[0];
        if (!emit((struct reading){old.time,old.payload},old.source)) return SINK_ERROR;
        enum fetch response=next(old.source,&r);
        if (response==ERROR) return INPUT_ERROR;
        if (response==END) { --n; if (n) a[0]=a[n]; }
        else {
            if (r.time<old.time) return ORDER_ERROR;
            a[0]=(struct entry){r.time,r.payload,old.source};
        }
        repair(a,n,0);
    }
    return MERGED;
}
/* --- */
#include <stdio.h>
#include <inttypes.h>
_Static_assert(sizeof(struct workspace)<=32768, "Workspace exceeds 32 KiB");
static struct reading sm_input[128], sm_front[512];
static unsigned sm_count, sm_init, sm_ack, sm_fail;
static int sm_start[512], sm_len[512], sm_i[512], sm_error[512], sm_pending[512];
static int sm_expected=-1, sm_broken, sm_kind;
static enum status sm_stop=MERGED;
__attribute__((no_sanitize_coverage))
enum fetch next(unsigned source, struct reading *out) {
    if (sm_stop != MERGED || source>=sm_count || sm_broken) {
        sm_broken=1; return ERROR;
    }
    int first=sm_init<sm_count;
    if (first ? source!=sm_init : (int)source!=sm_expected) {
        sm_broken=1; return ERROR;
    }
    if (first) ++sm_init;
    else sm_expected=-1;
    int i=sm_i[source]++;
    if (i==sm_len[source]) {
        if (!sm_error[source]) return END;
        sm_stop=INPUT_ERROR; return ERROR;
    }
    if (i>sm_len[source]) { sm_broken=1; return ERROR; }
    if (sm_kind) {
        out->time=sm_kind==-1 ? 7 : (uint64_t)i;
        out->payload=(uint32_t)(1000*i + 511-source);
    } else *out=sm_input[sm_start[source]+i];
    if (!first && out->time<sm_front[source].time) sm_stop=ORDER_ERROR;
    sm_front[source]=*out;
    sm_pending[source]=1;
    return OK;
}
__attribute__((no_sanitize_coverage))
bool emit(struct reading value, unsigned source) {
    if (sm_stop!=MERGED || sm_init!=sm_count || sm_expected!=-1 || source>=sm_count ||
        !sm_pending[source] || sm_broken || sm_front[source].time!=value.time ||
        sm_front[source].payload!=value.payload) {
        sm_broken=1; return false;
    }
    if (sm_kind) {
        unsigned want=sm_kind==-1 ? sm_ack/3 : sm_ack%512;
        if (source!=want) { sm_broken=1; return false; }
    }
    if (sm_ack+1==sm_fail) { sm_stop=SINK_ERROR; return false; }
    if (!sm_kind) printf("%u %" PRIu64 " %" PRIu32 "\n",source,value.time,value.payload);
    ++sm_ack;
    sm_pending[source]=0;
    sm_expected=(int)source;
    return true;
}
int main(void) {
    if (scanf("%d",&sm_kind)!=1 || sm_kind>512 || sm_kind<-2) return 1;
    if (sm_kind<0) {
        sm_count=512;
        for (int i=0; i<512; ++i) sm_len[i]=sm_kind==-1 ? 3 : 160;
    } else {
        sm_count=(unsigned)sm_kind; sm_kind=0;
        if (scanf("%u",&sm_fail)!=1) return 1;
        int total=0;
        for (unsigned i=0; i<sm_count; ++i) {
            if (scanf("%d%d",&sm_len[i],&sm_error[i])!=2 ||
                sm_len[i]<0 || sm_len[i]>128-total) return 1;
            sm_start[i]=total;
            for (int j=0; j<sm_len[i]; ++j) {
                struct reading *r=&sm_input[total++];
                if (scanf("%" SCNu64 "%" SCNu32,&r->time,&r->payload)!=2) return 1;
            }
        }
    }
    struct workspace scratch;
    enum status result=merge(sm_count,&scratch);
    if (sm_broken) { puts("Check callback order, tie handling and reads after a terminal event"); return 0; }
    if (result!=sm_stop) { puts("Incorrect terminal status"); return 0; }
    if (result==MERGED) {
        for (unsigned i=0; i<sm_count; ++i)
            if (sm_i[i]!=sm_len[i]+1) { puts("Source never reached END"); return 0; }
    }
    if (sm_kind==-1) puts("Ties checked");
    else if (sm_kind==-2) printf("%u readings checked\n",sm_ack);
    else {
        const char *name[]={"MERGED","INPUT_ERROR","SINK_ERROR","ORDER_ERROR"};
        puts(name[result]);
    }
    return 0;
}
