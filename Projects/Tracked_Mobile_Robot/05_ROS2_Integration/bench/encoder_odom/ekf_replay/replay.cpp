// Offline calls into the installed Jazzy RosEkf. No executor or live data source.
#include <robot_localization/ros_filter_types.hpp>
#include <robot_localization/filter_common.hpp>

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>
#include <stdexcept>

namespace rl = robot_localization;
using Imu = sensor_msgs::msg::Imu;
using Odom = nav_msgs::msg::Odometry;
constexpr int64_t second = 1000000000;
constexpr int64_t start = 10 * second;  // avoid zero/negative timestamps
constexpr int phases = 10;

static void check(bool ok, const char *message) {
  if (!ok) throw std::runtime_error(message);
}

template<typename M>
static typename M::SharedPtr read_message(size_t size) {
  check(size > 0 && size < 4096, "bad packet length");
  rclcpp::SerializedMessage buf(size);
  auto &data = buf.get_rcl_serialized_message();
  check(bool(std::cin.read(reinterpret_cast<char *>(data.buffer), size)), "short packet");
  data.buffer_length = size;
  auto msg = std::make_shared<M>();
  rclcpp::Serialization<M>().deserialize_message(&buf, msg.get());
  return msg;
}

struct Sample {
  int64_t stamp, arrival;
  Imu::SharedPtr imu;
  Odom::SharedPtr wheel;
};

static rl::CallbackData channel(const std::string &name, int axis) {
  std::vector<bool> fields(15);
  if (axis >= 0) fields.at(axis) = true;
  return {name, fields, int(axis >= 0), false, false, false, std::numeric_limits<double>::max()};
}

class Replay : public rl::RosEkf {
  const rl::CallbackData none = channel("unused", -1);
  const rl::CallbackData vx = channel("odom0_twist", rl::StateMemberVx);
  const rl::CallbackData wz = channel("imu0_twist", rl::StateMemberVyaw);

  void feed(const Sample &s, int64_t stamp) {
    const auto before = measurement_queue_.size();
    const rclcpp::Time time(stamp, RCL_ROS_TIME);
    if (s.imu) {
      s.imu->header.stamp = time;
      imuCallback(s.imu, "imu0", none, wz, none);
    } else {
      s.wheel->header.stamp = time;
      odometryCallback(s.wheel, "odom0", none, vx);
    }
    check(measurement_queue_.size() == before + 1, "EKF did not enqueue one measurement");
  }

public:
  explicit Replay(const rclcpp::NodeOptions &opt) : rl::RosEkf(opt) {}

  void configure() {
    initialize();
    check(frequency_ == 30 && two_d_mode_ && base_link_frame_id_ == "base_footprint"
          && world_frame_id_ == "odom" && !smooth_lagged_data_ && !publish_transform_,
          "unexpected USB EKF configuration");
    check(get_parameter("odom0_config").as_bool_array() == vx.update_vector_
          && get_parameter("imu0_config").as_bool_array() == wz.update_vector_,
          "unexpected EKF input masks");
  }

  void play(const std::string &name, const std::vector<Sample> &events, double z,
            int64_t duration, bool pc, int phase) {
    geometry_msgs::msg::TransformStamped tf;
    tf.header.frame_id = "base_footprint";
    tf.child_frame_id = "imu_link";
    tf.transform.translation.z = z;
    tf.transform.rotation.w = 1;
    check(tf_buffer_->setTransform(tf, "offline", true), "invalid IMU transform");

    size_t index = 0;
    int64_t previous = 0;
    // Visit identical update instants for both header choices. Never feed future data.
    const int hz = int(frequency_);
    for (int k = -24; ; ++k) {
      const auto tick = start + ((int64_t(k) * phases + phase) * second) / (phases * hz);
      if (tick > start + duration + 950000000) break;
      while (index < events.size() && events[index].arrival <= tick) {
        const auto &s = events[index++];
        feed(s, pc ? s.arrival : s.stamp);
      }
      if (!index) continue;
      integrateMeasurements(rclcpp::Time(tick, RCL_ROS_TIME));
      Odom msg;
      check(measurement_queue_.empty() && getFilteredOdometryMessage(&msg)
            && validateFilterOutput(&msg), "invalid filtered state");
      const auto stamp = rclcpp::Time(msg.header.stamp).nanoseconds();
      check(previous <= stamp && stamp <= tick, "filter time outside replay window");
      previous = stamp;
      const auto &p = msg.pose.pose;
      std::cout << name << ' ' << pc << ' ' << phase << ' ' << tick - start << ' '
                << stamp - start << ' ' << p.position.x * 1000 << ' ' << p.position.y * 1000
                << ' ' << 2 * std::atan2(p.orientation.z, p.orientation.w) << '\n';
    }
    check(index == events.size(), "missing input at end of replay");
  }
};

static void run() {
  rclcpp::NodeOptions options;
  options.arguments({"ekf_filter_node"});

  auto fresh = [&]() {
    auto ekf = std::make_shared<Replay>(options);
    ekf->configure();
    check(ekf->getFilter().getProcessNoiseCovariance()(rl::StateMemberVx, rl::StateMemberVx) > 0, "zero forward process noise");
    return ekf;
  };
  auto ekf = fresh();
  std::cout << std::setprecision(13);
  std::string name;
  int duration_ms, count;
  double z;
  while (std::cin >> name >> duration_ms >> z >> count) {
    check(duration_ms > 0 && duration_ms <= 5000 && count > 1 && count < 500, "bad run");
    std::vector<Sample> events;
    for (int i = 0; i < count; ++i) {
      char kind;
      int arrival_ms, size;
      check(bool(std::cin >> kind >> arrival_ms >> size) && std::cin.get() == '\n', "bad packet");
      Sample s{};
      if (kind == 'G') s.imu = read_message<Imu>(size);
      else if (kind == 'W') s.wheel = read_message<Odom>(size);
      else throw std::runtime_error("unexpected sensor");
      s.stamp = rclcpp::Time(s.imu ? s.imu->header.stamp : s.wheel->header.stamp).nanoseconds();
      s.arrival = start + int64_t(arrival_ms) * 1000000;
      check(s.stamp <= s.arrival && (!i || s.arrival > events.back().arrival), "bad clock");
      events.push_back(s);
    }
    for (int phase = 0; phase < phases; ++phase) {
      for (bool pc : {false, true}) {
        // RosFilter::reset() can clear the default process noise. Use a new instance.
        if (!ekf) ekf = fresh();
        ekf->play(name, events, z, int64_t(duration_ms)*1000000, pc, phase);
        ekf.reset();
      }
    }
  }
  check(std::cin.eof(), "bad stream");
}

int main(int argc, char **argv) {
  rclcpp::init(argc, argv);
  try {
    run();
  } catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    rclcpp::shutdown();
    return 1;
  }
  rclcpp::shutdown();
}
