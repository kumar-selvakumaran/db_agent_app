# Database Agent


## AWS EC2 instance monolithic deployment

- create ec2 instance:
  - add rule with
    - `type = custom tcp port`
    - `port range = 8501`
    - `source type = anywhere`

- run `deploy_aws_ec2.sh`
