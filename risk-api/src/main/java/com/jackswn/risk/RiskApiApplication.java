package com.jackswn.risk;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cache.annotation.EnableCaching;

@SpringBootApplication
@EnableCaching
public class RiskApiApplication {

    public static void main(String[] args) {
        SpringApplication.run(RiskApiApplication.class, args);
    }
}
