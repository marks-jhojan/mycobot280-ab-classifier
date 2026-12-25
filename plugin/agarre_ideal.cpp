// Unión temporal ideal: no simula una fuerza de agarre ni certifica fricción.
#include <gazebo/gazebo.hh>
#include <gazebo/physics/physics.hh>
#include <gazebo_ros/node.hpp>
#include <std_msgs/msg/string.hpp>
#include <mutex>
#include <string>
namespace gazebo {
class AgarreIdeal : public ModelPlugin {
 physics::ModelPtr robot_, caja_;
 physics::JointPtr union_;
 event::ConnectionPtr update_;
 gazebo_ros::Node::SharedPtr node_;
 rclcpp::Subscription<std_msgs::msg::String>::SharedPtr sub_;
 rclcpp::Publisher<std_msgs::msg::String>::SharedPtr pub_;
 std::mutex mutex_; std::string pending_;
 void status(const std::string &s) {std_msgs::msg::String m;m.data=s;pub_->publish(m);}
 public:
 void Load(physics::ModelPtr model,sdf::ElementPtr sdf) override {
  robot_=model;node_=gazebo_ros::Node::Get(sdf);
  for(auto link:robot_->GetLinks())for(auto collision:link->GetCollisions()){
   collision->SetCategoryBits(2);collision->SetCollideBits(1);
  }
  pub_=node_->create_publisher<std_msgs::msg::String>("/practica_ia/grasp_state",10);
  sub_=node_->create_subscription<std_msgs::msg::String>("/practica_ia/grasp_cmd",10,[this](std_msgs::msg::String::SharedPtr m){std::lock_guard<std::mutex> l(mutex_);pending_=m->data;});
  update_=event::Events::ConnectWorldUpdateBegin(std::bind(&AgarreIdeal::Update,this));
 }
 void Update() {
  std::string cmd;{std::lock_guard<std::mutex> l(mutex_);cmd.swap(pending_);}if(cmd.empty())return;
  auto sep=cmd.find('|');if(sep==std::string::npos)return;
  auto op=cmd.substr(0,sep), name=cmd.substr(sep+1);
  if(op=="prepare") {
   auto box=robot_->GetWorld()->ModelByName(name);
   if(!box){status("error|"+name+"|modelo_ausente");return;}
   for(auto link:box->GetLinks())for(auto collision:link->GetCollisions()){
    collision->SetCategoryBits(4);collision->SetCollideBits(5);
   }
   status("prepared|"+name+"|colisiones_ideal_configuradas");
  } else if(op=="attach") {
   if(union_){status("error|"+name+"|ya_sujeta");return;}
   auto box=robot_->GetWorld()->ModelByName(name);auto grip=robot_->GetLink("gripper_base");
   if(!box||!grip){status("error|"+name+"|modelo_ausente");return;}
   auto tcp=grip->WorldPose().CoordPositionAdd(ignition::math::Vector3d(0,.080,0));
   if((tcp-box->WorldPose().Pos()).Length()>.018){status("error|"+name+"|fuera_del_tcp");return;}
   auto motor=robot_->GetJoint("gripper_controller");
   if(!motor||motor->Position(0)>.08){status("error|"+name+"|pinza_abierta");return;}
   auto link=box->GetLink("carton");if(!link){status("error|"+name+"|link_ausente");return;}
   link->SetCollideMode("none");
   union_=robot_->GetWorld()->Physics()->CreateJoint("fixed",robot_);
   union_->Load(grip,link,ignition::math::Pose3d::Zero);union_->Init();caja_=box;
   status("attached|"+name+"|union_ideal");
  } else if(op=="detach") {
   if(!union_||!caja_||caja_->GetName()!=name){status("error|"+name+"|sin_union");return;}
   union_->Detach();union_.reset();auto link=caja_->GetLink("carton");link->SetCollideMode("all");
   for(auto collision:link->GetCollisions()){collision->SetCategoryBits(4);collision->SetCollideBits(5);}
   caja_.reset();status("detached|"+name+"|liberada");
  }
 }
};GZ_REGISTER_MODEL_PLUGIN(AgarreIdeal)
}
