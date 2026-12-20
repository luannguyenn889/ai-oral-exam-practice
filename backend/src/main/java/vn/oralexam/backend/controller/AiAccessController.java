package vn.oralexam.backend.controller;

import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;
import vn.oralexam.backend.entity.Course;
import vn.oralexam.backend.repository.CourseRepository;

@RestController
@RequestMapping("/api/ai-access")
public class AiAccessController {
    private final CourseRepository courses;

    public AiAccessController(CourseRepository courses) {
        this.courses = courses;
    }

    @GetMapping
    public Map<String, String> authorize(
            @RequestParam(defaultValue = "read") String operation,
            @RequestParam(required = false) String course,
            Authentication authentication) {
        boolean admin = hasRole(authentication, "ADMIN");
        boolean instructor = hasRole(authentication, "INSTRUCTOR");
        boolean student = hasRole(authentication, "STUDENT");
        String userId = authentication != null && authentication.getName() != null
                ? authentication.getName()
                : "";
        if (operation.equals("internal")) {
            if (!hasRole(authentication, "AI_INTERNAL")) throw forbidden();
            return Map.of("role", "internal", "userId", userId);
        }
        if (operation.equals("admin")) {
            if (!admin) throw forbidden();
            return Map.of("role", "admin", "userId", userId);
        }
        if (!admin && !instructor && !student) throw forbidden();
        if (operation.equals("staff")) {
            if (!admin && !instructor) throw forbidden();
        } else if (operation.equals("read") || operation.equals("write")) {
            String courseKey = Course.ragKey(course);
            if (courseKey.isEmpty()) throw forbidden();
            var matching = courses.findByActiveTrue().stream()
                    .filter(candidate -> Course.ragKey(candidate.getCode()).equals(courseKey)).toList();
            if (matching.size() != 1) throw forbidden();
            Course resolved = matching.getFirst();
            if (operation.equals("write") && !admin && (!instructor || resolved.getCreatedBy() == null
                    || !resolved.getCreatedBy().toString().equals(authentication.getName()))) {
                throw forbidden();
            }
        } else if (!operation.equals("chat") && !operation.equals("speech")) {
            throw forbidden();
        }
        return Map.of(
                "role", admin ? "admin" : instructor ? "instructor" : "student",
                "userId", userId);
    }

    private static boolean hasRole(Authentication authentication, String role) {
        return authentication != null && authentication.getAuthorities().stream()
                .anyMatch(authority -> authority.getAuthority().equals("ROLE_" + role));
    }

    private static ResponseStatusException forbidden() {
        return new ResponseStatusException(HttpStatus.FORBIDDEN, "Bạn không có quyền truy cập tài nguyên AI này.");
    }
}
