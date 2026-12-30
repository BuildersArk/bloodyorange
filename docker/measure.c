/* measure INPUT OUTPUT -- CMD...   prints: wall_ns cpu_us maxrss_kib exit_status
   Kept tiny and static: a child inherits its launcher's peak RSS, so a Python launcher
   would put a floor of about 10 MB under every result. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 5) return 2;
    int in = open(argv[1], O_RDONLY | O_CLOEXEC);
    int out = open(argv[2], O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    if (in < 0 || out < 0) { perror("measure"); return 2; }
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    pid_t p = fork();
    if (p < 0) { perror("fork"); return 2; }
    if (p == 0) {
        dup2(in, 0); dup2(out, 1);
        execvp(argv[4], argv + 4);
        perror("exec"); _exit(127);
    }
    int st; struct rusage r;
    if (wait4(p, &st, 0, &r) < 0) { perror("wait4"); return 2; }
    clock_gettime(CLOCK_MONOTONIC, &b);
    long long ns = (b.tv_sec - a.tv_sec) * 1000000000LL + (b.tv_nsec - a.tv_nsec);
    long long us = (r.ru_utime.tv_sec + r.ru_stime.tv_sec) * 1000000LL + r.ru_utime.tv_usec + r.ru_stime.tv_usec;
    printf("%lld %lld %ld %d\n", ns, us, r.ru_maxrss, WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st));
    return 0;
}
