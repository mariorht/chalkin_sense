// Chalkin Sense - Buffer circular de muestras (FIFO)
// Licencia: GPL-3.0
#pragma once

#include <cstddef>
#include <cstdint>

struct Sample {
  uint32_t tsMs;
  float kg;
};

template <size_t N>
class RingBuffer {
public:
  bool push(const Sample &s) {
    if (count_ == N) return false; // lleno: el llamador cuenta la pérdida
    buf_[tail_] = s;
    tail_ = (tail_ + 1) % N;
    count_++;
    return true;
  }

  bool pop(Sample &out) {
    if (count_ == 0) return false;
    out = buf_[head_];
    head_ = (head_ + 1) % N;
    count_--;
    return true;
  }

  size_t available() const { return count_; }
  bool full() const { return count_ == N; }
  void clear() { head_ = tail_ = count_ = 0; }

private:
  Sample buf_[N];
  size_t head_ = 0;
  size_t tail_ = 0;
  size_t count_ = 0;
};
