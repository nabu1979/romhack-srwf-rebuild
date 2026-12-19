// Test-only host of the unchanged approved Mednafen M68K core.
// Executes the original local V2.20 decoder bytes; no game bytes embedded.
#include <mednafen/hw_cpu/m68k/m68k.h>
#include <fstream>
#include <iostream>
#include <vector>
#include <stdexcept>
#include <cstdint>
#include <algorithm>
using namespace Mednafen;
static std::vector<uint8_t> memory(524288);
static uint8_t MDFN_FASTCALL read8(uint32 a) {
    if(a >= memory.size()) throw std::runtime_error("oracle read outside RAM");
    return memory[a];
}
static uint16 MDFN_FASTCALL read16(uint32 a) {
    if(a & 1) throw std::runtime_error("unaligned oracle read");
    return (uint16(read8(a)) << 8) | read8(a + 1);
}
static void MDFN_FASTCALL write8(uint32, uint8) { throw std::runtime_error("unexpected write"); }
static void MDFN_FASTCALL write16(uint32, uint16) { throw std::runtime_error("unexpected write"); }
int main(int argc, char **argv) {
    try {
        if(argc != 2) throw std::runtime_error("usage: velocity_oracle original_driver");
        std::ifstream driver(argv[1], std::ios::binary);
        if(!driver) throw std::runtime_error("driver open");
        driver.read(reinterpret_cast<char*>(memory.data()), memory.size());
        if(driver.gcount() <= 0x35fc || !driver.eof()) throw std::runtime_error("driver size");
        M68K cpu;
        cpu.BusReadInstr = read16; cpu.BusRead8 = read8; cpu.BusRead16 = read16;
        cpu.BusWrite8 = write8; cpu.BusWrite16 = write16;
        unsigned v, seed, table[10];
        while(std::cin >> v >> seed) {
            if(v > 127) throw std::runtime_error("velocity bounds");
            for(unsigned &x : table) if(!(std::cin >> x) || x > 255) throw std::runtime_error("table bytes");
            std::copy(table, table + 10, memory.begin() + 0x10000);
            // Upper register bits and initial CCR are varied to detect accidental dependencies.
            for(unsigned i=0; i<16; i++) cpu.DA[i] = 0x9e3779b9u * (seed + i + 1);
            cpu.D[6] = (cpu.D[6] & ~255u) | v;
            cpu.A[1] = 0x10000; cpu.A[6] = 0x20000;
            cpu.PC = 0x3554; cpu.timestamp = 0; cpu.XPending = 0; cpu.IPL = 0; cpu.SRHB = 0x27;
            cpu.Flag_C = seed & 1; cpu.Flag_X = seed & 2; cpu.Flag_Z = seed & 4;
            cpu.Flag_N = seed & 8; cpu.Flag_V = seed & 16;
            unsigned steps = 0;
            while(cpu.PC != 0x35fc) {
                if(cpu.PC < 0x3554 || cpu.PC >= 0x35fc || ++steps > 100)
                    throw std::runtime_error("unexpected decoder control flow");
                cpu.Step();
            }
            if(cpu.XPending) throw std::runtime_error("CPU exception");
            std::cout << (cpu.D[6] & 65535) << '\n';
        }
        return 0;
    } catch(const std::exception &e) { std::cerr << e.what() << '\n'; return 1; }
}
